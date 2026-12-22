"""teeth_specks.py IN OUT : skin inside her teeth -> white (owner 2026-12-20 "Even theeth has skin color in it").
Box round the teeth (white faces x -33.9..-25.3, z 112.2..115.2, expanded 1 mm). (1) skin components inside the box under 0.8 mm2
that touch white more than any other colour -> white; (2) skin faces whose 0.25 mm neighbourhood is > 55 % white -> white (3 passes).
Geometry-free (labels only), so it can run after any round that keeps the mouth triangles."""
import sys, numpy as np, scipy.sparse as sp, scipy.sparse.csgraph as cg
from scipy.spatial import cKDTree
d = dict(np.load(sys.argv[1])); V, F, L = d["v"], d["f"], d["l"].copy()
C = V[F].mean(1); A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
box = (C[:, 0] > -35) & (C[:, 0] < -24.2) & (C[:, 1] > -37.2) & (C[:, 1] < -32) & (C[:, 2] > 111.2) & (C[:, 2] < 116.2)
e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1)
fid = np.repeat(np.arange(len(F)), 3); key = e[:, 0].astype(np.int64) * len(V) + e[:, 1]
o = np.argsort(key); ks = key[o]; s = ks[1:] == ks[:-1]; a, b = fid[o][:-1][s], fid[o][1:][s]
m = box[a] & box[b] & (L[a] == 0) & (L[b] == 0)
n, comp = cg.connected_components(sp.coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(F),) * 2), directed=False)
sk = np.where(box & (L == 0))[0]; ar = np.bincount(comp[sk], A[sk], n); t1 = 0
for cid in np.unique(comp[sk][ar[comp[sk]] < 0.8]):
    fs = np.where(comp == cid)[0]
    nb = np.concatenate([b[np.isin(a, fs)], a[np.isin(b, fs)]]); nb = nb[L[nb] != 0]
    if len(nb) and np.bincount(L[nb]).argmax() == 2: L[fs] = 2; t1 += A[fs].sum()
idx = np.where(box)[0]; T = cKDTree(C[idx]); t2 = 0
for it in range(3):
    s0 = idx[L[idx] == 0]; nb = T.query_ball_point(C[s0], 0.25, workers=-1); fl = []
    for f, q in zip(s0, nb):
        q = idx[q]; w = A[q]; 
        if w.sum() > 0 and w[L[q] == 2].sum() / w.sum() > 0.55: fl.append(f)
    if not fl: break
    fl = np.array(fl); L[fl] = 2; t2 += A[fl].sum()
print("skin islands -> white %.3f mm2, enclosed skin -> white %.3f mm2" % (t1, t2))
d["l"] = L; np.savez_compressed(sys.argv[2], **d)
