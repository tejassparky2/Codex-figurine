"""people.py MESH.npz OUT.npy : which person every triangle belongs to: 0 older boy, 1 father, 2 mother, 3 small boy.  Cloth by colour, skin / hair patches by their neighbours; hands lying on
a neighbour are listed on their own: 4 father's right hand, 5 father's left hand, 6 mother's left hand."""
import sys, numpy as np; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
z = np.load(sys.argv[1]); v, f, l = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int); N = 'skin black white green blue purple gold silver red'.split(); n = {k: i for i, k in enumerate(N)}
c = v[f].mean(1); a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); k = e[:, 0] * len(v) + e[:, 1]; t = np.tile(np.arange(len(f)), 3); o = np.argsort(k); s = k[o][1:] == k[o][:-1]; A, B = t[o][:-1][s], t[o][1:][s]
g = l.copy(); head = np.isin(l, [n['skin'], n['black'], n['white'], n['silver']] + ([n['red']] if l.max() >= 8 else [])); q = np.where(head, 100, l); ok = q[A] == q[B]
comp = connected_components(coo_matrix((np.ones(ok.sum()), (A[ok], B[ok])), shape=(len(f),) * 2), directed=False)[1]; P = np.full(len(f), -1)
ar = np.bincount(comp, a); cen = np.stack([np.bincount(comp, a * c[:, i]) / ar for i in range(3)], 1); first = np.unique(comp, return_index=True)[1]
for i in np.argsort(-ar):
    if ar[i] < 20: break
    print(i, 'skin/hair' if q[first[i]] == 100 else N[q[first[i]]], round(ar[i]), cen[i].round(1).tolist())
np.save(sys.argv[2], comp)
