"""v55_islands.py IN OUT MAX_MM2 [--list] : colour islands smaller than MAX_MM2 take the colour they share most edge with (flakes a line end leaves behind).
--list prints them (label, mm2, centre) and writes nothing.  Labels in --keep 2,.. are never touched; --skin X = own limit for skin (label 0); --at=x,y,z,max: islands under max mm2 at that point."""
import sys, numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
a = sys.argv; d = np.load(a[1], allow_pickle=True); V, F, L = d["v"].astype(float), d["f"].astype(np.int64), d["l"].astype(int).copy(); A = float(a[3]); AT = [tuple(float(t) for t in q[5:].split(',')) for q in a if q.startswith('--at=')]; SK = float(a[a.index("--skin") + 1]) if "--skin" in a else A; keep = [int(x) for x in a[a.index("--keep") + 1].split(",")] if "--keep" in a else []
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; C = V[F].mean(1); n = len(F)
e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); f = np.tile(np.arange(n), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; s = (e[1:] == e[:-1]).all(1); i, j = f[:-1][s], f[1:][s]; ln = np.linalg.norm(V[e[:-1][s][:, 0]] - V[e[:-1][s][:, 1]], axis=1)
for it in range(3):
    same = L[i] == L[j]; c = connected_components(sp.coo_matrix((np.ones(same.sum()), (i[same], j[same])), shape=(n, n)), directed=False)[1]; m = np.bincount(c, ar); first = np.zeros(c.max() + 1, int); first[c] = L; small = np.flatnonzero(m < np.where(first == 0, SK, A)); small = small[~np.isin(first[small], keep)]
    for x, y, zz, mx in AT:                                   # a bigger flake by hand: the island under this point
        k = np.flatnonzero(np.linalg.norm(C - [x, y, zz], axis=1) < .4); small = np.union1d(small, [q for q in np.unique(c[k]) if m[q] < mx]).astype(int)
    if not len(small): break
    cut = ~same; w = {}
    issm = np.zeros(len(m), bool); issm[small.astype(int)] = True
    for p, q in ((i, j), (j, i)):
        k = cut & issm[c[p]]
        for cc, lab, l in zip(c[p][k], L[q][k], ln[k]): w.setdefault(cc, {}).setdefault(lab, 0.); w[cc][lab] += l
    tot = 0
    for cc in small:
        if cc not in w: continue
        new = max(w[cc], key=w[cc].get); fm = np.flatnonzero(c == cc) if len(small) < 400 or m[cc] > .02 else None
        if it == 0 and m[cc] > .02: print("island", first[cc], "->", new, "%.3f mm2" % m[cc], C[fm].mean(0).round(1))
        first[cc] = new; tot += m[cc]
    if "--list" in a: break
    L = np.where(issm[c], first[c], L); print("pass", it, len(small), "islands %.2f mm2" % tot)
if "--list" not in a: np.savez(a[2], **{k: (L.astype(d["l"].dtype) if k == "l" else d[k]) for k in d.files})
