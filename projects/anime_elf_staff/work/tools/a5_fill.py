"""A5 speck pass on the NEW islands only (a5_islands.json 'new'): skin islands < 0.5 mm2 in the eyes (enclosed by the
lash black) -> neighbour majority; any other new island < 0.15 mm2 (cuff/button cut slivers) -> neighbour majority.
Black lash bumps in the eyes are kept (real clay geometry).  usage (cwd work/): a5_fill.py in.npz out.npz"""
import sys, json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
IN, OUT = sys.argv[1], sys.argv[2]
z = dict(np.load(IN)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
LL = L.copy(); LL[LL == 5] = 3
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fid = np.tile(np.arange(len(F)), 3)
E.sort(1); key = E[:, 0] * len(V) + E[:, 1]; o = np.argsort(key); k = key[o]; f = fid[o]
same = k[1:] == k[:-1]; a, b = f[:-1][same], f[1:][same]
ok = LL[a] == LL[b]
n, cl = connected_components(coo_matrix((np.ones(ok.sum()), (a[ok], b[ok])), shape=(len(F), len(F))), directed=False)
car = np.bincount(cl, ar); cen = np.stack([np.bincount(cl, V[F].mean(1)[:, j] * ar) for j in range(3)], 1) / car[:, None]
new = json.load(open("a5_islands.json"))["new"]
changed = []
for lab_, mm2, c, where in new:
    if (where == "eyes" and lab_ == 1):
        continue
    lim = 0.5 if (where == "eyes" and lab_ == 0) else 0.15
    if mm2 >= lim:
        continue
    cand = np.flatnonzero((np.linalg.norm(cen - np.array(c), axis=1) < 0.2) & (car < lim))
    for ci in cand:
        fs = np.flatnonzero(cl == ci)
        if not len(fs) or LL[fs[0]] != lab_:
            continue
        m = np.isin(a, fs) ^ np.isin(b, fs); nb = np.where(np.isin(a[m], fs), b[m], a[m])
        if not len(nb):
            continue
        new_l = np.bincount(LL[nb], ar[nb]).argmax()
        L[fs] = new_l; changed.append(dict(from_=int(lab_), to=int(new_l), mm2=round(float(car[ci]), 3), at=np.round(cen[ci], 1).tolist(), zone=where))
z["l"] = L.astype(np.int16)
np.savez(OUT, **z); json.dump(changed, open("a5_fill.json", "w"), indent=1)
print(len(changed), "islands merged"); [print(" ", c) for c in changed]
