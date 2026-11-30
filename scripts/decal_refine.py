#!/usr/bin/env python3
"""Decal refine: paint small designed features (irises, lash lines, eye whites, dots)
at sub-triangle resolution, from a 2-D class map seen by a front camera.

    python scripts/decal_refine.py mesh.npz cls.npy ids.npy out.npz --cam X0 Z1 PPM \
        --win x0 x1 z0 z1 [--win ...] [--levels 2] [--lock mask.npy] [--min-mm2 0.08]

numpy-only port of Codex-figurine `claude works/*/tools/decal_refine.py`
(identical in cap-bust, couple-army-doctor and hiker; used on most jobs since
2026-11-25; the cap bust was approved on its first colour pass with it).

Why: a 1 M-triangle figurine has ~0.35 mm edges, so a 2.5-4 mm iris is 8-12
triangles across and per-triangle paint turns its round sides into straight
slanted lines.  Faces inside the windows are refined (conforming red-green
midpoint subdivision: no T-junctions, surface unchanged) and every sub-face
takes the class of the 2-D design map at its own centroid, if the front camera
really sees that face there (the ID-map pixel equals the sub-face's parent).

Inputs:
  mesh.npz  v, f, l, and parent (source printable face per face; contour_split
            output has it); without parent each face is its own parent
  cls.npy   2-D class map from the front orthographic camera (-1 = no decision)
  ids.npy   same-size map of parent face IDs from that camera (-1 = background)
  --cam X0 Z1 PPM   col = (x - X0) * PPM, row = (Z1 - z) * PPM  (camera looks along +y)
Asserts 0 open edges and unchanged surface area.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshops  # noqa: E402


def refine(v, f, l, par, sel):
    """One conforming level: selected faces -> 4; faces with one split edge -> 2."""
    nf = len(f)
    e = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1), axis=2)
    key = e[..., 0] * (len(v) + 1) + e[..., 1]
    uk, inv = np.unique(key.ravel(), return_inverse=True)
    inv = inv.reshape(nf, 3)
    while True:
        marked = np.zeros(len(uk), bool)
        marked[inv[sel].ravel()] = True
        cnt = marked[inv].sum(1)
        grow = ~sel & (cnt >= 2)
        if not grow.any():
            break
        sel = sel | grow
    ue = np.stack([uk // (len(v) + 1), uk % (len(v) + 1)], 1)
    mid = np.full(len(uk), -1, np.int64)
    mi = np.flatnonzero(marked)
    mid[mi] = len(v) + np.arange(len(mi))
    v = np.r_[v, v[ue[mi]].mean(1)]
    a, b, c = f[:, 0], f[:, 1], f[:, 2]
    mab, mbc, mca = mid[inv[:, 0]], mid[inv[:, 1]], mid[inv[:, 2]]
    out_f, out_i = [f[~sel & (cnt == 0)]], [np.flatnonzero(~sel & (cnt == 0))]
    s = np.flatnonzero(sel)
    for tri in ([a, mab, mca], [mab, b, mbc], [mca, mbc, c], [mab, mbc, mca]):
        out_f.append(np.stack([t[s] for t in tri], 1))
        out_i.append(s)
    one = ~sel & (cnt == 1)
    for m_, p0, p1, opp in [(mab, a, b, c), (mbc, b, c, a), (mca, c, a, b)]:
        q = np.flatnonzero(one & (m_ >= 0))
        out_f += [np.stack([p0[q], m_[q], opp[q]], 1), np.stack([m_[q], p1[q], opp[q]], 1)]
        out_i += [q, q]
    idx = np.concatenate(out_i)
    return v, np.concatenate(out_f), l[idx], par[idx]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mesh"); p.add_argument("cls"); p.add_argument("ids"); p.add_argument("out")
    p.add_argument("--cam", type=float, nargs=3, required=True)
    p.add_argument("--win", type=float, nargs=4, action="append", required=True)
    p.add_argument("--levels", type=int, default=2)
    p.add_argument("--lock")
    p.add_argument("--min-mm2", type=float, default=.08)
    p.add_argument("--clean-everywhere", action="store_true")
    A = p.parse_args(argv)
    z = np.load(A.mesh)
    v = np.asarray(z["v"], float); f = np.asarray(z["f"], np.int64)
    l = np.asarray(z["l"]).astype(np.int64)
    par = np.asarray(z["parent"] if "parent" in z.files else np.arange(len(f)), np.int64)
    cls = np.load(A.cls); ids = np.load(A.ids); H, W = ids.shape; X0, Z1, PPM = A.cam
    lock = np.load(A.lock) if A.lock else None
    area0 = meshops.face_normals_areas(v, f)[1].sum()
    seen = np.zeros(int(max(par.max(), ids.max())) + 1, bool)
    seen[ids[ids >= 0]] = True

    def in_win(pts):
        k = np.zeros(len(pts), bool)
        for x0, x1, z0, z1 in A.win:
            k |= (pts[:, 0] >= x0) & (pts[:, 0] <= x1) & (pts[:, 2] >= z0) & (pts[:, 2] <= z1)
        return k

    for _ in range(A.levels):
        cen = v[f].mean(1)
        vis = seen[par] & in_win(cen)
        if lock is not None:
            vis &= ~lock[par]
        v, f, l, par = refine(v, f, l, par, vis)
    cen = v[f].mean(1)
    col = np.floor((cen[:, 0] - X0) * PPM).astype(int)
    row = np.floor((Z1 - cen[:, 2]) * PPM).astype(int)
    ok = in_win(cen) & (col >= 0) & (col < W) & (row >= 0) & (row < H)
    ok[ok] &= (ids[row[ok], col[ok]] == par[ok]) & (cls[row[ok], col[ok]] >= 0)
    if lock is not None:
        ok &= ~lock[par]
    new = l.copy()
    new[ok] = cls[row[ok], col[ok]]
    # islands under --min-mm2 inside the windows take the label they share the
    # longest border with (pixel aliasing, hidden sub-faces at visibility edges)
    _, area_f = meshops.face_normals_areas(v, f)
    fa, fb, ev = meshops.face_adjacency(f, len(v))
    EL = np.linalg.norm(v[ev[:, 0]] - v[ev[:, 1]], axis=1)
    inw = np.ones(len(f), bool) if A.clean_everywhere else in_win(cen)
    fixed = 0
    K = int(new.max()) + 1
    for _ in range(6):
        same = new[fa] == new[fb]
        nc, cc = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])),
                                                 shape=(len(f),) * 2), directed=False)
        ar = np.bincount(cc, weights=area_f, minlength=nc)
        win_cc = np.bincount(cc, weights=inw.astype(float), minlength=nc) > 0
        small = (ar < A.min_mm2) & win_cc
        if not small.any():
            break
        d = ~same
        B = coo_matrix((np.r_[EL[d], EL[d]], (np.r_[cc[fa[d]], cc[fb[d]]],
                                              np.r_[new[fb[d]], new[fa[d]]])),
                       shape=(nc, K)).toarray()
        tgt = B.argmax(1)
        chg = small[cc] & ~(lock[par] if lock is not None else np.zeros(len(f), bool))
        fixed += int(chg.sum())
        new[chg] = tgt[cc[chg]]
    assert meshops.open_edge_count(f, len(v)) == 0, "open edges"
    area1 = area_f.sum()
    assert abs(area1 - area0) / area0 < 1e-9, "area changed"
    np.savez(A.out, v=v, f=f, l=new.astype("u1"), parent=par)
    print(f"decal refine: {len(z['f'])} -> {len(f)} faces | repainted {ok.sum()} sub-faces, "
          f"labels changed {(new != l).sum()}, {fixed} speck sub-faces merged | "
          f"watertight, area {area1:.6f} = {area0:.6f} mm2")


if __name__ == "__main__":
    main()
