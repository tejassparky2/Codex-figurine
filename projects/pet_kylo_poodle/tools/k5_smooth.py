"""Kylo s5: smooth the black nose + mouth edges (C5 csmooth idea): per-vertex black indicator in the nose/mouth zone,
Laplacian-smoothed (ITER passes ~ sigma 0.3 mm), conforming cut at 0.5 (watertight), zone faces relabelled by the
field (black vs their old non-black colour).  Then coat pieces < 50 mm2 inside the mouth -> black.
in work/final.npz -> work/final_s5.npz"""
import sys, numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/scripts"); sys.path.insert(0, r"C:/Users/tejas/Documents/figurines")
import meshops
from pipeline import conforming_cut as CC
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
ITER = int(sys.argv[1]) if len(sys.argv) > 1 else 12
z = np.load("work/final.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); P = z["parent"]
C = V[F].mean(1)
ZONES = [np.array([6.9, -45.1, 88.9]), np.array([2.1, -39.3, 79.1])]       # nose, mouth centres
zone = np.zeros(len(F), bool)
for c in ZONES: zone |= np.linalg.norm(C - c, axis=1) < 9.0
zv = np.zeros(len(V), bool); zv[F[zone].ravel()] = True
# vertex indicator
cnt = np.bincount(F.ravel(), minlength=len(V)).astype(float)
blk = np.bincount(F.ravel(), weights=np.repeat(L == 1, 3).astype(float), minlength=len(V)) / np.maximum(cnt, 1)
e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; e = e[zv[e[:, 0]] & zv[e[:, 1]]]
A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(V), len(V))).tocsr()
A.data[:] = 1; deg = np.asarray(A.sum(1)).ravel(); W = diags(1 / np.maximum(deg, 1)) @ A
s = blk.copy()
for _ in range(ITER):
    s2 = W @ s; s = np.where(zv & (deg > 0), 0.5 * s + 0.5 * s2, s)
field = np.where(zv, s - 0.5, np.nan)
ring = np.zeros(len(V), bool)        # keep the zone's outer rim fixed: no cut on its last ring
V2, F2, arrs, ncut = CC.split(V, F, field, [L, P, zone.astype(np.int8)])
L2, P2, Z2 = arrs; Z2 = Z2.astype(bool)
fv = np.r_[field, np.full(len(V2) - len(field), np.nan)]
# new vertices: interpolate the field from the cut edge = 0 exactly
fv[len(field):] = 0.0
fc = np.nanmean(fv[F2], 1)
old = L2.copy()
isb = Z2 & (fc > 0); notb = Z2 & (fc < 0)
L2[isb] = 1
# faces that were black and are now outside: take the most common non-black neighbour colour (white muzzle)
L2[notb & (old == 1)] = 2
print("cut faces", ncut, "black faces changed in", int((isb & (old != 1)).sum()), "out", int((notb & (old == 1)).sum()))
# coat pieces < 50 mm2 near the mouth -> black
nrm, area = meshops.face_normals_areas(V2, F2)
ei, ej, _ = meshops.face_adjacency(F2, len(V2)); same = L2[ei] == L2[ej]; n = len(F2)
_, cid = connected_components(coo_matrix((np.ones(same.sum()), (ei[same], ej[same])), shape=(n, n)), directed=False)
ca = np.bincount(cid, area); C2 = V2[F2].mean(1)
for k in np.unique(cid[(L2 == 0) & Z2]):
    m = cid == k
    if ca[k] < 50: L2[m] = 1; print("coat piece -> black", round(ca[k], 1), C2[m].mean(0).round(1))
print("open edges", meshops.open_edge_count(F2, len(V2)))
np.savez("work/final_s5.npz", v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.int8), parent=P2.astype(np.int32))
