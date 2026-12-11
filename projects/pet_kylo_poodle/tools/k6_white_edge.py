"""Kylo s6: light smoothing of every white/coat edge (spikes are triangle-sized): band = faces within BAND mm of a
white/coat edge, away from the eyes and black; vertex white-indicator Laplacian-smoothed ITER passes; conforming cut
at 0.5; band faces take white (>0) or coat (<0).  in -> out npz  [ITER] [eyes]"""
import sys, json, numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/scripts"); sys.path.insert(0, r"C:/Users/tejas/Documents/figurines")
import meshops
from pipeline import conforming_cut as CC
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree
src, dst = sys.argv[1], sys.argv[2]; ITER = int(sys.argv[3]) if len(sys.argv) > 3 else 8; BAND = 0.8
z = np.load(src); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); P = z["parent"]
C = V[F].mean(1)
ei, ej, _ = meshops.face_adjacency(F, len(V))
x = ((L[ei] == 0) & (L[ej] == 2)) | ((L[ei] == 2) & (L[ej] == 0))
seed = np.unique(np.r_[ei[x], ej[x]])
d, _ = cKDTree(C[seed]).query(C, distance_upper_bound=BAND)
band = np.isfinite(d) & (L != 1)
EYES = len(sys.argv) > 4 and sys.argv[4] == "eyes"     # 'eyes': smooth ONLY the eye whites' coat edges
near = np.zeros(len(F), bool)
for e in json.load(open("work/eyes.json")).values():
    near |= np.linalg.norm(C - np.array(e["iris_c"]), axis=1) <= 7.5
band &= near if EYES else ~near
bv = np.zeros(len(V), bool); bv[F[band].ravel()] = True
fixed = np.zeros(len(V), bool); fixed[F[~band].ravel()] = True          # band border vertices keep their value
cnt = np.bincount(F.ravel(), minlength=len(V)).astype(float)
wht = np.bincount(F.ravel(), weights=np.repeat(L == 2, 3).astype(float), minlength=len(V)) / np.maximum(cnt, 1)
e = np.r_[F[band][:, [0, 1]], F[band][:, [1, 2]], F[band][:, [2, 0]]]
A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(V), len(V))).tocsr()
A.data[:] = 1; deg = np.asarray(A.sum(1)).ravel(); W = diags(1 / np.maximum(deg, 1)) @ A
s = wht.copy(); free = bv & ~fixed
for _ in range(ITER):
    s = np.where(free, 0.5 * s + 0.5 * (W @ s), s)
field = np.where(free, s - 0.5, np.nan)
V2, F2, arrs, ncut = CC.split(V, F, field, [L, P, band.astype(np.int8)])
L2, P2, B2 = arrs; B2 = B2.astype(bool)
fv = np.r_[field, np.zeros(len(V2) - len(field))]
fc = np.nanmean(np.where(np.isnan(fv[F2]), np.nan, fv[F2]), 1)
ok = B2 & np.isfinite(fc)
L2[ok & (fc > 0)] = 2; L2[ok & (fc < 0)] = 0
print("band faces", int(band.sum()), "cut", ncut, "open edges", meshops.open_edge_count(F2, len(V2)), "faces", len(F2))
np.savez(dst, v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.int8), parent=P2.astype(np.int32))
