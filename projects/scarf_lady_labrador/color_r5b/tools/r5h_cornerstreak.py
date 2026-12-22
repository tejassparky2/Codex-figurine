"""r5h_cornerstreak.py IN OUT : the thin black dash past the outer corner of her left eye (front / R35 / R60): black islands
under 0.6 mm2 beside the outer corner, not joined to lash or brow, take the surrounding colour."""
import sys, numpy as np, scipy.sparse as sp, scipy.sparse.csgraph as cg
d = dict(np.load(sys.argv[1])); V, F, L = d["v"], d["f"], d["l"].copy()
C = V[F].mean(1); A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1)
fid = np.repeat(np.arange(len(F)), 3); key = e[:, 0].astype(np.int64) * len(V) + e[:, 1]
o = np.argsort(key); ks = key[o]; s = ks[1:] == ks[:-1]; a, b = fid[o][:-1][s], fid[o][1:][s]
m = (L[a] == 1) & (L[b] == 1)
n, comp = cg.connected_components(sp.coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(F),) * 2), directed=False)
blk = np.where(L == 1)[0]; ar = np.bincount(comp[blk], A[blk], n)
box = (C[:, 0] > -24.5) & (C[:, 0] < -15) & (C[:, 2] > 121) & (C[:, 2] < 131) & (C[:, 1] < -26)
cand = np.unique(comp[blk[box[blk]]]); tot = 0
for cid in cand:
    if ar[cid] >= 0.6: continue
    fs = np.where(comp == cid)[0]
    nb = np.concatenate([b[np.isin(a, fs)], a[np.isin(b, fs)]]); nb = nb[L[nb] != 1]
    if len(nb): L[fs] = np.bincount(L[nb]).argmax(); tot += A[fs].sum(); print("island at", np.round(C[fs].mean(0), 2), "%.3f mm2" % A[fs].sum())
d["l"] = L; np.savez_compressed(sys.argv[2], **d); print("total %.3f mm2" % tot)
