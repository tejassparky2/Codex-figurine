"""r1d G9b: skin pieces on his head that only touch black (hair / frame): the 6.3 mm2 skin patch in the back hair at
working (-19.3, 10.9, 188.4) (inherited from r1c, seen in the 41-view sweep from behind; the sculpt there is hair
strands, no ear) and skin specks < 0.01 mm2 inside the frame -> black.  usage: g9_hairpatch.py in.npz prot out.npz"""
import sys, os, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1d  # noqa
z = r1d.load(sys.argv[1], 'groom'); V = z['V']; F = z['f'].astype(np.int64); L = z['l'].astype(np.int64)
prot = np.load(sys.argv[2]).astype(bool)
C = V[F].mean(1); A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1); fid = np.repeat(np.arange(len(F)), 3)
key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; s = ks[1:] == ks[:-1]
fa = fid[o][:-1][s]; fb = fid[o][1:][s]; same = L[fa] == L[fb]
n, lab = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False)
ar = np.bincount(lab, A, n); cz = np.bincount(lab, C[:, 2] * A, n) / np.maximum(ar, 1e-12)
d = ~same; other = np.zeros(n, bool)
for x, y in ((fa[d], fb[d]), (fb[d], fa[d])):
    other[lab[x][L[y] != 1]] = True
first = np.zeros(n, np.int64); first[lab] = L
cands = np.flatnonzero((first == 0) & (cz > 176) & ~other & (ar < 8.0))
m = np.isin(lab, cands) & ~prot
L[m] = 1
info = {"pieces": [[int(c), round(float(ar[c]), 3)] for c in cands], "to_black_mm2": round(float(A[m].sum()), 3)}
z['l'] = L.astype(np.int16); r1d.save(sys.argv[3], z, 'groom'); np.save(sys.argv[3].replace('.npz', '_prot.npy'), prot)
json.dump(info, open(sys.argv[3] + '.json', 'w')); print(info)
