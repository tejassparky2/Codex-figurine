"""v49_blob.py IN OUT : small blue pieces (< 8 mm2, not joined to the main scarf / sweater) in the hair under the right earlobe -> black"""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = dict(np.load(sys.argv[1], allow_pickle=True)); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].copy(); k = np.where(L == 3)[0]; f = F[k]; n = len(V)
e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); i = np.tile(np.arange(len(k)), 3); key = e[:, 0] * n + e[:, 1]; o = np.argsort(key); s = key[o][1:] == key[o][:-1]; a, b = i[o][1:][s], i[o][:-1][s]
c = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(k),) * 2))[1]; T = V[f]; A = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; C = T.mean(1); S = np.bincount(c, A)
box = (C > [-50, -30, 113.5]).all(1) & (C < [-38, -8, 120]).all(1); print("pieces", [(round(S[q], 2), C[c == q].mean(0).round(1).tolist()) for q in np.unique(c[box]) if S[q] > .05][:12])
m = box & (S[c] < 8); L[k[m]] = 1; print("to black mm2", A[m].sum().round(2)); z["l"] = L; np.savez(sys.argv[2], **z)
