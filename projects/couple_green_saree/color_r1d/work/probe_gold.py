import sys, os
sys.path.insert(0, os.getcwd())
import numpy as np, r1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = r1d.load(sys.argv[1], "groom"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"]
zone = np.load(sys.argv[2])
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); C = V[F].mean(1)
idx = np.flatnonzero(L == 3); sub = F[idx]
e = np.sort(np.stack([sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]], 1).reshape(-1, 2), 1)
fid = np.repeat(np.arange(len(idx)), 3); key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
n, lab = connected_components(coo_matrix((np.ones(same.sum()), (fid[o][:-1][same], fid[o][1:][same])), shape=(len(idx), len(idx))), directed=False)
ar = np.bincount(lab, A[idx]); zz = np.bincount(lab, zone[idx].astype(float))
for k in np.argsort(-ar):
    if zz[k] == 0: continue
    m = idx[lab == k]
    print(k, round(ar[k], 2), int(zz[k]), C[m].mean(0).round(2))
