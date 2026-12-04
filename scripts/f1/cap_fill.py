#!/usr/bin/env python3
"""F1 glue: one colour per SMALL glue cap.
fig.py parts gives every cap face the label of the nearest own face by centroid (pipeline/parts.py).  A small contact
cap (a wrist cut out of a bangle) is triangulated as a fan of long spokes, so the spokes carry the rim's colours far
inward as strands (couple F1 d800: gold/skin spokes in the groom's bangle cap = 8 autocheck leaks).  Such a cap is
glued against the other part and never seen, so it takes ONE label: the colour holding most of its rim LENGTH.
A long seam cap (the gown hem cut along the groom's shoe, 52 mm2) really has two colours side by side; one colour for
all of it left the gown's bottom edge as 4 gold strands (d800c), so caps above --max-area keep the parts.py labels.
Idempotent: the parts.py labels are recomputed first.
    python scripts/f1/cap_fill.py parts_dir [--max-area 30]"""
import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import meshops  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("parts"); ap.add_argument("--max-area", type=float, default=30.0)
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
    elen = np.linalg.norm(V[ev[rim, 0]] - V[ev[rim, 1]], axis=1)
    votes = np.zeros((n, int(L.max()) + 1))
    np.add.at(votes, (comp[cf], L[of]), elen)
    rep = []
    for c in np.unique(comp[cap]):
        m = cap & (comp == c); A = float(area[m].sum())
        if A <= a.max_area and votes[c].sum() > 0:
            L[m] = int(votes[c].argmax()); rep.append(f"{A:.1f} mm2 -> {int(votes[c].argmax())}")
        else:
            rep.append(f"{A:.1f} mm2 kept")
    z["l"] = L.astype(np.asarray(z["l"]).dtype)
    np.savez(p, **z)
    print(f"{p.name}: caps [{'; '.join(rep)}], {int((L != old).sum())} faces changed")
