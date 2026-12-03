"""Third step on grandma's left cuff: keep cuff_fix.py's clean band edge. Of the gold that cuff_open.py removed (A minus
B), give back every connected piece that stays within RESTORE mm of the gold B kept (thin teeth along the band edge);
pieces that reach further (the gold dot in the fold, the sliver, a drip) stay red.
usage: python cuff_restore.py A.npz B.npz out.npz [RESTORE]"""
import sys
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
A, B = np.load(sys.argv[1]), np.load(sys.argv[2]); T = float(sys.argv[4]) if len(sys.argv) > 4 else 0.6
v, f = A["v"].astype(float), A["f"].astype(np.int64); la, lb = A["l"], B["l"].copy()
V = v[f]; area = 0.5 * np.linalg.norm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), axis=1); c = V.mean(1)
D = (la == 7) & (lb != 7); K = np.flatnonzero(lb == 7)
e = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1).reshape(-1, 2), 1)
key = e[:, 0] * (len(v) + 1) + e[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]
same = np.flatnonzero(ks[1:] == ks[:-1]); fi = np.repeat(np.arange(len(f)), 3)[o]; x, y = fi[same], fi[same + 1]
ok = D[x] & D[y]; lab = connected_components(sp.coo_matrix((np.ones(ok.sum()), (x[ok], y[ok])), shape=(len(f), len(f))), directed=False)[1]
idx = np.flatnonzero(D); dist = cKDTree(c[K]).query(c[idx])[0]
mx = np.zeros(lab.max() + 1); np.maximum.at(mx, lab[idx], dist)
back = idx[mx[lab[idx]] <= T]; gone = idx[mx[lab[idx]] > T]
lb[back] = 7
print(f"restored {len(back)} faces ({area[back].sum():.2f} mm2); left red {len(gone)} faces ({area[gone].sum():.2f} mm2)")
d = {k: B[k] for k in B.files}; d["l"] = lb; np.savez_compressed(sys.argv[3], **d); print("wrote", sys.argv[3])
