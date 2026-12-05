"""list same-label components in a ball: comps.py part.npz X,Y,Z R [labels]"""
import sys, numpy as np
sys.path.insert(0, '.')
import r6
d = r6.load(sys.argv[1]); c = np.array([float(x) for x in sys.argv[2].split(',')]); R = float(sys.argv[3])
labs = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else [0, 1, 2, 3, 4]
V, F, L = d['v'], d['f'], d['l']; cen = V[F].mean(1); _, ar = r6.normals(V, F)
reg = np.linalg.norm(cen - c, axis=1) < R
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
idx = np.flatnonzero(reg); fa, fb = r6.adjacency(F[idx]); Ls = L[idx]
same = Ls[fa] == Ls[fb]
g = coo_matrix((np.ones(same.sum(), bool), (fa[same], fb[same])), shape=(len(idx), len(idx)))
n, comp = connected_components(g, directed=False)
area = np.bincount(comp, ar[idx], n)
for k in np.argsort(-area):
    lab = Ls[comp == k][0]
    if lab not in labs: continue
    m = comp == k
    pr = d['protect'][idx[m]].mean()
    print(f'lab {lab} area {area[k]:8.4f} mm2 n {m.sum():6d} cen {np.round(cen[idx[m]].mean(0), 2)} prot {pr:.2f}')
