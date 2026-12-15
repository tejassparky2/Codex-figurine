"""r3: specks inside designed features (pg3_specks rule, any model): inside spheres round given points, every
connected same-label face component smaller than MAXA mm2 whose whole border is ONE other label takes that label
(a 1-face white dot in an iris, a skin speck in a lash).  Labels in --only are the only ones changed (default all).
usage: t2_specks.py IN.npz OUT.npz x,y,z,r [x,y,z,r ...] [--maxa 0.02] [--only 0,1,2] [--majority] [--to L]"""
import sys, json, argparse
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("spheres", nargs="+")
ap.add_argument("--maxa", type=float, default=0.02); ap.add_argument("--only", default=""); ap.add_argument("--majority", action="store_true", help="border may hold several labels: take the commonest"); ap.add_argument("--to", type=int, default=-1, help="force this target label"); a_ = ap.parse_args()
z = dict(np.load(a_.inp)); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
C = V[F].mean(1); A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
sel = np.zeros(len(F), bool)
for s in a_.spheres:
    x, y, zz, r = (float(t) for t in s.split(",")); sel |= np.linalg.norm(C - [x, y, zz], axis=1) < r
fi = np.flatnonzero(sel); n = len(fi)
# edge adjacency inside the region
e = np.sort(np.concatenate([F[fi][:, [0, 1]], F[fi][:, [1, 2]], F[fi][:, [2, 0]]]), 1)
own = np.tile(np.arange(n), 3)
key = e[:, 0] * (V.shape[0] + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]
same = ks[1:] == ks[:-1]
fa, fb = own[o][:-1][same], own[o][1:][same]
only = set(int(t) for t in a_.only.split(",")) if a_.only else None
info = {"changed_faces": 0, "changed_mm2": 0.0, "components": 0}
for it in range(3):
    lab = L[fi]
    m = lab[fa] == lab[fb]
    g = coo_matrix((np.ones(m.sum()), (fa[m], fb[m])), shape=(n, n))
    nc, comp = connected_components(g, directed=False)
    area = np.bincount(comp, A[fi], nc)
    small = area < a_.maxa
    # border labels per component
    bm = ~m
    ca, cb = comp[fa[bm]], comp[fb[bm]]
    la, lb = lab[fb[bm]], lab[fa[bm]]
    cc = np.concatenate([ca, cb]); ll = np.concatenate([la, lb])
    ch = 0
    for c_ in np.flatnonzero(small):
        nb = np.unique(ll[cc == c_]) if False else None
    # vectorised: for each small comp, the set of border labels
    ordr = np.lexsort((ll, cc)); cc2, ll2 = cc[ordr], ll[ordr]
    uniq = np.concatenate([[True], (cc2[1:] != cc2[:-1]) | (ll2[1:] != ll2[:-1])])
    cu, lu = cc2[uniq], ll2[uniq]
    nlab = np.bincount(cu, minlength=nc)
    one = small & (nlab == 1)
    tgt = np.full(nc, -1); tgt[cu[one[cu]]] = lu[one[cu]]
    if a_.majority:      # commonest border label (edge count) for every small component
        k2 = cc * 16 + ll; uk, kc = np.unique(k2, return_counts=True); kc_c, kc_l = uk // 16, uk % 16
        o2 = np.lexsort((-kc, kc_c)); first = np.concatenate([[True], kc_c[o2][1:] != kc_c[o2][:-1]])
        cm, lm = kc_c[o2][first], kc_l[o2][first]
        sm = small[cm]; tgt[cm[sm]] = lm[sm]; one = small & (tgt >= 0)
    if a_.to >= 0:
        tgt[small] = a_.to; one = small.copy()
    flip = one[comp] & (tgt[comp] >= 0)
    if only is not None:
        flip &= np.isin(lab, list(only))
    # never flip a component that touches the region border (unknown neighbours): area check is enough at r >> maxa
    if not flip.any():
        break
    L[fi[flip]] = tgt[comp[flip]]
    info["changed_faces"] += int(flip.sum()); info["changed_mm2"] += float(A[fi[flip]].sum())
    info["components"] += int(len(np.unique(comp[flip])))
info["changed_mm2"] = round(info["changed_mm2"], 4)
z["l"] = L.astype(z["l"].dtype); np.savez(a_.out, **z); print(json.dumps(info))
