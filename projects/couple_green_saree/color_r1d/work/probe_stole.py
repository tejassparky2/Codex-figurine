import sys, os
sys.path.insert(0, os.getcwd())
import numpy as np, r1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = r1d.load("work/groom_g2.npz", "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"]
def comps(mask):
    idx = np.flatnonzero(mask); sub = F[idx]
    e = np.sort(np.c_[sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]].reshape(-1, 2), 1)
    fid = np.repeat(np.arange(len(idx)), 3)
    key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
    a = fid[o][:-1][same]; b = fid[o][1:][same]
    G = coo_matrix((np.ones(len(a)), (a, b)), shape=(len(idx), len(idx)))
    n, lab = connected_components(G, directed=False); return idx, lab, n
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
C = V[F].mean(1)
for col in (4, 3):
    idx, lab, n = comps(L == col)
    ar = np.bincount(lab, A[idx]); top = np.argsort(-ar)[:8]
    for t in top:
        m = idx[lab == t]
        print(col, t, round(ar[t], 1), C[m].min(0).round(1), C[m].max(0).round(1))
print("bbox", V.min(0).round(1), V.max(0).round(1))
