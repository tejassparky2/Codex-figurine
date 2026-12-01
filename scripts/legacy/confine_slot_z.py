#!/usr/bin/env python3
"""Confine a filament to a height band, so one toolhead can print two colours.

A 4-toolhead machine can still print 5 colours if two of them never appear in
the same layer: load the first, and swap the spool once the last layer that
needs it is done. The catch is that "never in the same layer" has to be true,
and on a painted bust it usually is not -- not because the region is there, but
because SPECKLE is. Measured on the statue: the eye-white slot spanned 4.0 mm to
104.9 mm, and only 20.2% of its area was at the face. 59.6% was scattered over
the saree, below 56 mm.

That speckle is a defect on its own terms -- white flecks across a saree -- and
removing it is what makes the swap legal. So this does one thing: every face of
the named slot whose centroid falls outside the band is given back to its
neighbours, by majority vote over shared edges, iterated until the region is
absorbed. Faces with no unmasked neighbour fall back to the nearest remaining
palette colour in Lab.

Nothing moves geometrically and no other slot is touched, so the result still
passes verify_3mf.py unchanged.
"""
import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh3mf import read_3mf, write_colorgroup_3mf  # noqa: E402


def srgb_to_lab(rgb):
    a = np.asarray(rgb, float) / 255.0
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805],
                  [0.2126, 0.7152, 0.0722],
                  [0.0193, 0.1192, 0.9505]])
    xyz = a @ M.T / np.array([0.95047, 1.0, 1.08883])
    g = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * g[:, 1] - 16,
                     500 * (g[:, 0] - g[:, 1]),
                     200 * (g[:, 1] - g[:, 2])], 1)


def adjacency(f):
    e = defaultdict(list)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        k = np.sort(f[:, [a, b]], axis=1)
        for i, (p, q) in enumerate(k):
            e[(p, q)].append(i)
    nb = defaultdict(list)
    for v in e.values():
        if len(v) == 2:
            nb[v[0]].append(v[1])
            nb[v[1]].append(v[0])
    return nb


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--confine", action="append", required=True,
                    metavar="#RRGGBB=ZMIN:ZMAX",
                    help="keep this slot only between ZMIN and ZMAX mm "
                         "(millimetres from the bottom of the model)")
    a = ap.parse_args()

    doc = read_3mf(a.src)
    m = doc.mesh
    v = np.asarray(m.vertices, float)
    f = np.asarray(m.triangles, int)
    ci = np.asarray(m.face_color_index).copy()
    pal = [h[:7].upper() for h in doc.colorgroup]
    plab = srgb_to_lab([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in pal])

    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
    zc = v[f].mean(1)[:, 2] - v[:, 2].min()

    mask = np.zeros(len(f), bool)
    targets = []
    for spec in a.confine:
        hexs, rng = spec.split("=")
        lo, hi = (float(x) for x in rng.split(":"))
        hexs = hexs.strip().upper()
        if hexs not in pal:
            raise SystemExit(f"{hexs} is not in this file: {', '.join(pal)}")
        i = pal.index(hexs)
        out = (ci == i) & ((zc < lo) | (zc > hi))
        keep = (ci == i) & ~out
        print(f"  {hexs}: keep {lo:.1f}-{hi:.1f} mm")
        print(f"     {out.sum():,} face(s) outside "
              f"({100*area[out].sum()/max(area[ci == i].sum(),1e-9):.1f}% of "
              f"the slot's area) -> given back to neighbours")
        print(f"     {keep.sum():,} face(s) kept "
              f"({area[keep].sum():.1f} mm^2)")
        mask |= out
        targets.append(i)

    if not mask.any():
        print("  nothing outside the band; writing unchanged")
        write_colorgroup_3mf(a.out, v, f, ci, pal)
        return

    nb = adjacency(f)
    todo = set(np.flatnonzero(mask))
    rounds = 0
    while todo:
        rounds += 1
        progressed = []
        for i in list(todo):
            votes = defaultdict(float)
            for j in nb.get(i, ()):
                if j not in todo:
                    votes[ci[j]] += area[j]
            if votes:
                progressed.append((i, max(votes, key=votes.get)))
        if not progressed:
            # islands with no settled neighbour: nearest remaining colour
            for i in list(todo):
                d = np.linalg.norm(plab - plab[ci[i]], axis=1)
                d[targets] = np.inf
                ci[i] = int(d.argmin())
            todo.clear()
            break
        for i, c in progressed:
            ci[i] = c
            todo.discard(i)
    print(f"  absorbed over {rounds} round(s)")

    write_colorgroup_3mf(a.out, v, f, ci, pal)
    print(f"\n  -> {a.out}")
    print("\nnext (mandatory):")
    print(f"  python3 scripts/render_3mf.py {a.out} -o <views>.png")
    print(f"  python3 scripts/verify_3mf.py {a.out}")


if __name__ == "__main__":
    main()
