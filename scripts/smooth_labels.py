#!/usr/bin/env python3
"""Clean ragged colour boundaries on an already-painted 3MF.

`paint_exact --smooth` SATURATES. Measured on chanel baby: 8, 16 and 24 all land
within 0.2% of each other (47,355 / 47,269 / 47,324 boundary edges), because by
then it has converged against a texture whose own colour boundaries are ragged.
Raising it buys nothing, so the rest has to be fixed on the labels.

Two operations on the face-adjacency graph:

  --close #HEX=N   dilate N then erode N. Fills NOTCHES and reconnects a line
                   broken by a small gap -- the thing that leaves a skin
                   coloured hole through a gold waistband.

  --smooth N       N rounds of a 2-RING majority filter.

Why 2-ring. A 1-ring filter sees only 3 neighbours, so "majority" means 2 of 3.
That cannot distinguish a staircase tooth from a genuine corner, and run
synchronously it OSCILLATES: measured here, rounds 2/3/4 flipped 3,427 / 3,420 /
3,418 faces, the same ones flapping back and forth, for a total boundary
reduction of 3.6%. The 2-ring neighbourhood is ~9-12 faces, enough to see the
local trend of a boundary, and `--frac` sets how strong the majority must be.

Thin features survive because they still hold their own 2-ring: a face in the
middle of a 3-face-wide band has most of its 2-ring in the same band. Check the
printed per-slot percentages -- if the thin slot is shrinking, lower --frac is
NOT the fix, raise it.

Updates are IN PLACE (asynchronous), which is what stops the oscillation.

    python scripts/smooth_labels.py in.3mf -o out.3mf \
        --close "#E6B325=3" --smooth 6 --frac 0.62 --protect "#F2E7DE"
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesh3mf
from mesh3mf import read_3mf


def face_adjacency(f, nfaces):
    """Sparse 1-ring face adjacency over shared edges."""
    a = np.sort(f[:, [0, 1]], axis=1)
    b = np.sort(f[:, [1, 2]], axis=1)
    c = np.sort(f[:, [2, 0]], axis=1)
    edges = np.vstack([a, b, c])
    fid = np.tile(np.arange(nfaces), 3)
    order = np.lexsort((edges[:, 1], edges[:, 0]))
    edges, fid = edges[order], fid[order]
    same = np.all(edges[1:] == edges[:-1], axis=1)
    i, j = fid[:-1][same], fid[1:][same]
    data = np.ones(len(i) * 2, dtype=np.float32)
    A = sp.csr_matrix((data, (np.concatenate([i, j]), np.concatenate([j, i]))),
                      shape=(nfaces, nfaces))
    A.data[:] = 1.0
    return A


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--close", action="append", default=[], metavar="#HEX=N")
    ap.add_argument("--smooth", type=int, default=0,
                    help="rounds of the 2-ring majority filter")
    ap.add_argument("--frac", type=float, default=0.62,
                    help="fraction of the 2-ring that must agree before a face "
                         "flips (default 0.62; raise it to protect thin slots)")
    ap.add_argument("--protect", action="append", default=[], metavar="#HEX")
    a = ap.parse_args()

    doc = read_3mf(a.model)
    m = doc.mesh
    v = np.asarray(m.vertices, float)
    f = np.asarray(m.triangles, int)
    ci = np.asarray(m.face_color_index).astype(np.int32).copy()
    pal = [h[:7].upper() for h in doc.colorgroup]
    n = len(f)
    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
    K = len(pal)

    print(f"  {n:,} faces, {K} slots")
    A1 = face_adjacency(f, n)
    A2 = ((A1 @ A1) + A1).tocsr()
    A2.setdiag(0)
    A2.eliminate_zeros()
    A2.data[:] = 1.0
    deg2 = np.asarray(A2.sum(axis=1)).ravel()
    print(f"  2-ring neighbourhood: mean {deg2.mean():.1f} faces")

    protect = {pal.index(h[:7].upper()) for h in a.protect if h[:7].upper() in pal}
    if protect:
        print(f"  protected: {[pal[i] for i in protect]}")

    src, dst = A1.nonzero()
    half = src < dst

    def boundary():
        return int((ci[src[half]] != ci[dst[half]]).sum())

    before = boundary()
    print(f"  colour-boundary edges before: {before:,}")

    for spec in a.close:
        hexs, _, r = spec.partition("=")
        r = int(r)
        si = pal.index(hexs.upper())
        mask = (ci == si).astype(np.float32)
        grown = mask.copy()
        for _ in range(r):
            grown = ((A1 @ grown) + grown > 0).astype(np.float32)
        shrunk = grown.copy()
        for _ in range(r):
            nb_all = A1 @ shrunk
            deg1 = np.asarray(A1.sum(axis=1)).ravel()
            shrunk = ((shrunk > 0) & (nb_all >= deg1 - 1e-6)).astype(np.float32)
        gain = (shrunk > 0) & (ci != si)
        for pi in protect:
            gain &= ci != pi
        ci[gain] = si
        print(f"  close {hexs} r={r}: +{gain.sum():,} face(s), {area[gain].sum():.1f} mm2")

    for r in range(a.smooth):
        onehot = sp.csr_matrix((np.ones(n, np.float32), (np.arange(n), ci)),
                               shape=(n, K))
        counts = np.asarray((A2 @ onehot).todense())
        best = counts.argmax(1)
        bestn = counts.max(1)
        flip = (best != ci) & (bestn >= a.frac * deg2)
        for pi in protect:
            flip &= ci != pi
            flip &= best != pi
        ci[flip] = best[flip].astype(np.int32)
        print(f"  smooth round {r + 1}: {int(flip.sum()):,} flipped   "
              f"boundary {boundary():,}")
        if flip.sum() == 0:
            break

    after = boundary()
    print(f"\n  colour-boundary edges: {before:,} -> {after:,}  "
          f"({100 * (before - after) / before:.1f}% smoother)")
    print("  face distribution:")
    for i, h in enumerate(doc.colorgroup):
        print(f"    {h[:7].upper()}  {100 * area[ci == i].sum() / area.sum():6.2f}%")

    mesh3mf.write_colorgroup_3mf(a.out, v, f, ci, doc.colorgroup)
    print(f"\n  -> {a.out}")


if __name__ == "__main__":
    main()
