"""r3 lap hands (owner r2 review: "hand still has leak": orange on the fingertips at the left end of the lap hands).
Clay rule (owner 2026-12-14): the finger surface is skin, the robe fold / flowers orange, the edge = the clay crease.
Method: signed curvature per vertex (umbrella Laplacian . normal / mean edge^2, smoothed 3 rings); skin GROWS from the
hand's skin faces into orange faces across non-concave surface (curvature > -KAPPA, the finger tubes) and stops at
the concave crease where a finger meets the robe or a flower; growth limited to GROW mm from the r2 hand skin and to
the lap box. Then the boundary is the crease (conforming: faces only, the crease band is ~0.1 mm wide at 0.035 mm
triangles). usage: r3_lap.py SRC DST [KAPPA=0.35] [GROW=4.0]"""
import sys, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path[:0] = ["../../../../scripts"]
import meshops, pal
src, dst = sys.argv[1], sys.argv[2]
KAPPA = float(sys.argv[3]) if len(sys.argv) > 3 else 0.35
GROW = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
z = np.load(src); V, F, L, cap = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64).copy(), z["cap"].astype(bool)
c = V[F].mean(1); fn, area = meshops.face_normals_areas(V, F)
box = (np.abs(c[:, 0]) < 16) & (c[:, 2] > 46) & (c[:, 2] < 66) & (c[:, 1] < -6) & ~cap   # v3: hands reach z 63
fb = np.flatnonzero(box)
vids = np.unique(F[fb]); vmap = -np.ones(len(V), np.int64); vmap[vids] = np.arange(len(vids))
Fl = vmap[F[fb]]; Vl = V[vids]
vn = np.zeros_like(Vl)
for k in range(3): np.add.at(vn, Fl[:, k], fn[fb] * area[fb, None])
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
E = np.unique(np.sort(np.r_[Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]], 1), axis=0)
n = len(Vl)
A = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr()
deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
el = np.linalg.norm(Vl[E[:, 0]] - Vl[E[:, 1]], axis=1); mel = np.bincount(E[:, 0], el, n) + np.bincount(E[:, 1], el, n)
mel = mel / np.maximum(np.bincount(E[:, 0], None, n) + np.bincount(E[:, 1], None, n), 1)
lap = (A @ Vl) / deg[:, None] - Vl
kv = 2 * np.einsum("ij,ij->i", lap, vn) / np.maximum(mel ** 2, 1e-9)       # > 0: concave (valley), < 0: convex (mm^-1)
for _ in range(3): kv = 0.5 * kv + 0.5 * (A @ kv) / deg
kf = kv[Fl]                                                                 # per face corners
concave = kf.max(1) > KAPPA
skin0 = L[fb] == pal.SKIN; orange = L[fb] == pal.ORANGE
# the hands: skin components in the lap box (> 20 mm2)
fa, fb2, _ = meshops.face_adjacency(Fl, n)
sw = skin0[fa] & skin0[fb2]
_, cp = connected_components(coo_matrix((np.ones(sw.sum()), (fa[sw], fb2[sw])), shape=(len(fb), len(fb))), directed=False)
ca = np.bincount(cp[skin0], area[fb][skin0], cp.max() + 1)
hand = skin0 & (ca[cp] > 20)
# geodesic-ish limit: Euclidean distance to the hand skin
from scipy.spatial import cKDTree
dh = cKDTree(c[fb][hand]).query(c[fb], workers=-1)[0]
grow_ok = orange & ~concave & (dh < GROW)
cur = hand.copy()
for it in range(400):
    nb = (cur[fa] & grow_ok[fb2]); nb2 = (cur[fb2] & grow_ok[fa])
    new = np.zeros(len(fb), bool); new[fb2[nb]] = True; new[fa[nb2]] = True; new &= ~cur
    if not new.any(): break
    cur |= new
gro = cur & orange
# fill: orange faces fully enclosed by skin + concave band next to grown skin (the crease band itself goes to skin
# if it is enclosed by skin on both sides, else stays orange = the edge)
L2 = L.copy(); L2[fb[gro]] = pal.SKIN
rep = {"kappa": KAPPA, "grow_mm": GROW, "orange_to_skin_mm2": round(float(area[fb][gro].sum()), 2), "iterations": it,
       "concave_faces_in_box_pct": round(100 * float(concave.mean()), 1)}
# the creases BETWEEN two fingers are concave too: orange slivers there (faces with >= 2 skin neighbours, near grown
# skin) -> skin, repeated; then orange pieces < 3 mm2 bounded > 80 % by skin -> skin. A robe|finger edge is stable
# (its faces have 1 skin neighbour).
lb = L2[fb].copy(); near_g = cKDTree(c[fb][cur]).query(c[fb], workers=-1)[0] < 1.0
nchg = 0
for _ in range(12):
    sk = lb == pal.SKIN; cnt = np.bincount(fa[sk[fb2]], None, len(fb)) + np.bincount(fb2[sk[fa]], None, len(fb))
    flip = (lb == pal.ORANGE) & (cnt >= 2) & near_g
    if not flip.any(): break
    lb[flip] = pal.SKIN; nchg += int(flip.sum())
# crease strips between fingers (concave, 0.2-0.5 mm wide, joined to the robe at their ends): morphological opening of
# the orange near the hands (radius OPEN mm): orange narrower than 2*OPEN -> skin; wider orange keeps its edge.
OPEN = 0.3
zone = cKDTree(c[fb][cur]).query(c[fb], workers=-1)[0] < 1.5
om = lb == pal.ORANGE
dS = cKDTree(c[fb][lb == pal.SKIN]).query(c[fb], workers=-1)[0]
core = om & (dS > OPEN)
back = om & (cKDTree(c[fb][core]).query(c[fb], workers=-1)[0] <= OPEN + 0.02)
strip = om & ~back & zone
lb[strip] = pal.SKIN; rep["finger_crease_strips_to_skin_mm2"] = round(float(area[fb][strip].sum()), 3)
om = lb == pal.ORANGE; so = om[fa] & om[fb2]
_, co = connected_components(coo_matrix((np.ones(so.sum()), (fa[so], fb2[so])), shape=(len(fb), len(fb))), directed=False)
cao = np.bincount(co[om], area[fb][om], co.max() + 1)
bo = om[fa] != om[fb2]; oside = np.where(om[fa], fa, fb2)[bo]; other = np.where(om[fa], fb2, fa)[bo]
tot = np.bincount(co[oside], None, co.max() + 1); sks = np.bincount(co[oside], (lb[other] == pal.SKIN).astype(float), co.max() + 1)
encl = om & (cao[co] < 3.0) & (sks[co] > 0.8 * np.maximum(tot[co], 1))
lb[encl] = pal.SKIN
fl = (lb != L2[fb]); L2[fb] = lb
rep["crease_slivers_to_skin_mm2"] = round(float(area[fb][fl].sum()), 3)
rep["total_orange_to_skin_mm2"] = round(float(area[fb][(L[fb] == pal.ORANGE) & (lb == pal.SKIN)].sum()), 2)
rep["skin_to_orange_mm2"] = round(float(area[fb][(L[fb] == pal.SKIN) & (lb != pal.SKIN)].sum()), 3)
print(json.dumps(rep)); json.dump(rep, open("r3_lap.json", "w"), indent=1)
np.savez(dst, v=V, f=F.astype(np.int32), l=L2.astype(np.int8), cap=cap)
