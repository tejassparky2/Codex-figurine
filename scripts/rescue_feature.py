#!/usr/bin/env python3
"""Recover a thin feature that quantisation and despeckling erased.

A mark only a millimetre or two wide loses twice. Faces straddling its edge
average its colour with the skin around it and quantise to the skin; the
survivors are then small enough that despeckling treats them as dirt. Measured
on a forehead tilak: the texture over the forehead was 15.2% near-white
(#E9F3F4, 300 vertices), and what reached the printed model was a couple of
fragments under 2 mm^2 that `clean_regions.py` was entitled to remove.

So go back to the texture and ask a narrower question in one place: inside this
box, is this face's own sampled colour light (or dark) enough to be the feature?
If so it takes the slot, regardless of what the global nearest-colour rule
decided. This adds no information that was not in the texture -- it only stops
a feature being outvoted by its surroundings.

Use it for marks you can point at: a tilak, a bindi, a lash line, an eye
highlight. It is not a general repaint, and a box big enough to need thought is
the wrong tool.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glbread import load_colored  # noqa: E402
from mesh3mf import read_3mf, write_colorgroup_3mf  # noqa: E402
from palette_from_input import to_lab  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("--donor", required=True, help="the textured GLB it was painted from")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--box", required=True,
                    metavar="X1:X2,Z1:Z2",
                    help="millimetres, X measured from the model's centre line "
                         "and Z from its base")
    ap.add_argument("--to", required=True, metavar="#RRGGBB",
                    help="slot the rescued faces take")
    ap.add_argument("--lighter", type=float,
                    help="rescue faces whose sampled Lab L exceeds this")
    ap.add_argument("--darker", type=float,
                    help="rescue faces whose sampled Lab L is below this")
    ap.add_argument("--dilate", type=int, default=0,
                    help="grow the rescued region by this many "
                         "rings of faces, so a stroke thinner "
                         "than the bead prints continuously")
    ap.add_argument("--front-only", action="store_true",
                    help="only faces on the front half of the model")
    a = ap.parse_args()
    if (a.lighter is None) == (a.darker is None):
        raise SystemExit("give exactly one of --lighter / --darker")

    doc = read_3mf(a.src)
    m = doc.mesh
    v = np.asarray(m.vertices, float)
    f = np.asarray(m.triangles, int)
    ci = np.asarray(m.face_color_index).copy()
    pal = [h[:7].upper() for h in doc.colorgroup]
    tgt = a.to.strip().upper()
    if tgt not in pal:
        raise SystemExit(f"{tgt} is not in this file: {', '.join(pal)}")
    slot = pal.index(tgt)

    dv, df, dcol = load_colored(a.donor)[:3]
    dv = np.asarray(dv, float)
    dcol = np.asarray(dcol, float)
    dcol = dcol * 255 if dcol.max() <= 1.0001 else dcol

    # put the donor in the target's frame: match height, centre, base at zero
    up = int(np.ptp(dv, axis=0).argmax())
    order = [i for i in range(3) if i != up] + [up]
    d = dv[:, order]
    s = np.ptp(v[:, 2]) / np.ptp(d[:, 2])
    d = d * s
    d[:, 0] -= d[:, 0].mean()
    d[:, 1] -= d[:, 1].mean()
    d[:, 2] -= d[:, 2].min()

    cen = v[f].mean(1).copy()
    cen[:, 0] -= v[:, 0].mean()
    cen[:, 1] -= v[:, 1].mean()
    cen[:, 2] -= v[:, 2].min()

    xs, zs = a.box.split(",")
    x1, x2 = (float(t) for t in xs.split(":"))
    z1, z2 = (float(t) for t in zs.split(":"))
    box = ((cen[:, 0] >= x1) & (cen[:, 0] <= x2)
           & (cen[:, 2] >= z1) & (cen[:, 2] <= z2))
    if a.front_only:
        box &= cen[:, 1] > np.quantile(cen[:, 1], 0.5)
    print(f"  box holds {box.sum():,} face(s)")
    if not box.any():
        raise SystemExit("empty box -- check the coordinates against the model")

    idx = np.flatnonzero(box)
    _, near = cKDTree(d).query(cen[idx], workers=-1)
    L = to_lab(dcol[near])[:, 0]
    hit = L > a.lighter if a.lighter is not None else L < a.darker
    was = ci[idx[hit]].copy()
    ci[idx[hit]] = slot

    if a.dilate:
        # A stroke about 1 mm wide is 2.5 beads at a 0.4 mm nozzle, and the
        # mesh triangles across it are coarser than the stroke, so it prints as
        # a dotted line rather than a mark. Grow it by whole rings of faces --
        # still inside the box, so nothing outside the feature is touched --
        # until it is wide enough for the extruder to lay down continuously.
        from collections import defaultdict as _dd
        eg2 = _dd(list)
        for xx, yy in ((0, 1), (1, 2), (2, 0)):
            kk = np.sort(f[:, [xx, yy]], axis=1)
            for j, (pp, qq) in enumerate(kk):
                eg2[(pp, qq)].append(j)
        nb2 = _dd(list)
        for val in eg2.values():
            if len(val) == 2:
                nb2[val[0]].append(val[1])
                nb2[val[1]].append(val[0])
        inbox = set(np.flatnonzero(box).tolist())
        grown = set(idx[hit].tolist())
        for _r in range(a.dilate):
            ring = set()
            for j in grown:
                for w in nb2.get(j, ()):
                    if w in inbox and w not in grown:
                        ring.add(w)
            grown |= ring
        extra = np.array(sorted(grown - set(idx[hit].tolist())), int)
        if len(extra):
            ci[extra] = slot
            print(f"  --dilate {a.dilate}: grew by {len(extra):,} face(s)")

    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    ar = 0.5 * np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
    print(f"  rescued {hit.sum():,} face(s), {ar[idx[hit]].sum():.2f} mm^2 -> {tgt}")
    for k in np.unique(was):
        n = int((was == k).sum())
        print(f"     taken from {pal[k]}: {n:,} face(s)")
    write_colorgroup_3mf(a.out, v, f, ci, pal)
    print(f"\n  -> {a.out}")


if __name__ == "__main__":
    main()
