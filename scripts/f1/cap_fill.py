#!/usr/bin/env python3
"""F1 glue: clean colours on the glue caps of fig.py parts.
fig.py parts gives every cap face the label of the nearest own face by centroid (pipeline/parts.py).  A contact cap (a
wrist cut out of a bangle) is triangulated as a fan of long spokes, so the spokes carry every short colour run of the
rim far inward as strands (couple F1 d800: gold/skin spokes in the groom's bangle cap = 8 autocheck leaks).
Modes (measured on the couple, F1 2026-12-05):
  rim   the rim's colours are first smoothed along the rim (length-weighted majority of the rim edges within
        --smooth-mm), then every cap face takes the colour of the nearest rim edge: wide sectors, no spokes, and a long
        seam cap keeps its two real colours side by side.
  all   (default) every cap patch takes ONE colour, the one holding most of its rim length.  d800c / b1: the
        bangle-cap spokes are gone (8 leaks -> 1), but the gown's bottom edge along the hem/shoe seam cap shows as 4
        gold strands (< 0.2 mm above the plate, against the glue face).  print_gate PASS on d800c, b1 and b0.
  small 'all' only for caps <= --max-area mm2, bigger caps keep the parts.py labels.  b0: 1 leak only, but
        print_gate FAILED: with the hem/shoe cap in mixed colours, the groom's black shoe (403 mm2) counts as an
        island inside purple with 29 % of its border on a crease.  'rim' fails the same way (and 3 leaks).
Idempotent: the parts.py labels are recomputed first.
    python scripts/f1/cap_fill.py parts_dir [--mode rim|all|small] [--smooth-mm 1.5] [--max-area 30]"""
import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import meshops  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("parts")
ap.add_argument("--mode", choices=("rim", "all", "small"), default="all")
ap.add_argument("--smooth-mm", type=float, default=1.5); ap.add_argument("--max-area", type=float, default=30.0)
a = ap.parse_args()
for p in sorted(Path(a.parts).glob("*.npz")):
    z = dict(np.load(p))
    if "cap" not in z or not np.any(z["cap"]):
        print(f"{p.name}: no cap"); continue
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L, cap = np.asarray(z["l"]).astype(int), np.asarray(z["cap"], bool)
    old = L.copy()
    cen = V[F].mean(1)
    L[cap] = L[~cap][cKDTree(cen[~cap]).query(cen[cap], workers=-1)[1]]          # the parts.py rule
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    both = cap[fa] & cap[fb]
    n = len(F)
    _, comp = connected_components(coo_matrix((np.ones(int(both.sum())), (fa[both], fb[both])), shape=(n, n)),
                                   directed=False)
    _, area = meshops.face_normals_areas(V, F)
    rim = cap[fa] ^ cap[fb]
    cf = np.where(cap[fa[rim]], fa[rim], fb[rim]); of = np.where(cap[fa[rim]], fb[rim], fa[rim])
    e0, e1 = V[ev[rim, 0]], V[ev[rim, 1]]
    elen = np.linalg.norm(e0 - e1, axis=1); mid = (e0 + e1) / 2
    K = int(L.max()) + 1
    rep = []
    for c in np.unique(comp[cap]):
        m = cap & (comp == c); A = float(area[m].sum())
        r = np.flatnonzero(comp[cf] == c)
        if len(r) == 0:
            rep.append(f"{A:.1f} mm2 no rim"); continue
        lr = L[of[r]]
        if a.mode == "rim":
            t = cKDTree(mid[r])
            votes = np.zeros((len(r), K))
            for i, nb in enumerate(t.query_ball_point(mid[r], a.smooth_mm)):
                np.add.at(votes[i], lr[nb], elen[r][nb])
            ls = votes.argmax(1)
            fm = np.flatnonzero(m)
            L[fm] = ls[t.query(cen[fm], workers=-1)[1]]
            rep.append(f"{A:.1f} mm2 rim {np.bincount(ls, minlength=K).tolist()}")
            continue
        v = np.bincount(lr, weights=elen[r], minlength=K)
        if a.mode == "all" or A <= a.max_area:
            L[m] = int(v.argmax()); rep.append(f"{A:.1f} mm2 -> {int(v.argmax())}")
        else:
            rep.append(f"{A:.1f} mm2 kept")
    z["l"] = L.astype(np.asarray(z["l"]).dtype)
    np.savez(p, **z)
    print(f"{p.name}: {a.mode}: caps [{'; '.join(rep)}], {int((L != old).sum())} faces changed")
