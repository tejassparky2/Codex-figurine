"""color_v8: per-label piece drift between two meshes (any triangulation).  Pieces >= MIN mm2 in A: the matching piece in B
is the same-label piece with the nearest centroid (< 1 mm); report pieces that vanished or changed area by > 25 %.
usage: comp_drift.py a.npz b.npz [MIN]"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, v8, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
MIN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.2
def pieces(p):
    z = np.load(p); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); per = z["person"].astype(np.int64)
    _, ar = meshops.face_normals_areas(V, F); c = V[F].mean(1)
    fa, fb, _ = meshops.face_adjacency(F, len(V)); e = (L[fa] == L[fb]) & (per[fa] == per[fb])
    n, cp = connected_components(coo_matrix((np.ones(e.sum()), (fa[e], fb[e])), shape=(len(F),) * 2), directed=False)
    A = np.bincount(cp, ar, n); C = np.zeros((n, 3)); np.add.at(C, cp, c * ar[:, None]); C /= np.maximum(A[:, None], 1e-12)
    lab = np.zeros(n, np.int64); lab[cp] = L; pp = np.zeros(n, np.int64); pp[cp] = per
    tot = np.bincount(L, ar, 8)
    return A, C, lab, pp, tot
A1, C1, l1, p1, t1 = pieces(sys.argv[1]); A2, C2, l2, p2, t2 = pieces(sys.argv[2])
print("label area mm2 A -> B:", {v8.NAMES[k]: (round(t1[k], 2), round(t2[k], 2)) for k in range(6)})
bad = 0
for k in range(6):
    i1 = np.flatnonzero((l1 == k) & (A1 >= MIN)); i2 = np.flatnonzero(l2 == k)
    tr = cKDTree(C2[i2])
    for i in i1:
        d, j = tr.query(C1[i], k=4)
        cand = [(dd, i2[jj]) for dd, jj in zip(np.atleast_1d(d), np.atleast_1d(j)) if dd < 1.0 and p2[i2[jj]] == p1[i]]
        if not cand:
            bad += 1; print(f"  GONE  {v8.NAMES[k]:5s} p{p1[i]} {A1[i]:.3f} mm2 at {np.round(C1[i], 1)}"); continue
        best = max(cand, key=lambda t: A2[t[1]])
        r = A2[best[1]] / A1[i]
        if abs(r - 1) > 0.25 and A1[i] < 50:
            bad += 1; print(f"  AREA  {v8.NAMES[k]:5s} p{p1[i]} {A1[i]:.3f} -> {A2[best[1]]:.3f} mm2 at {np.round(C1[i], 1)}")
print("pieces >=", MIN, "mm2 in A:", int((A1 >= MIN).sum()), "drifted:", bad)
