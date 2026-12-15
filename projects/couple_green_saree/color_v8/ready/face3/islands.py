import sys, numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\couple_green_saree\color_v8"); import v8
o = np.asarray(v8.heads()["bride"]["origin"])
for p in sys.argv[1:]:
    z = np.load(p); V = z["v"]; F = z["f"]; L = z["l"]; C = V[F].mean(1); head = np.linalg.norm(C - o, axis=1) < 16
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    E = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1); fid = np.repeat(np.arange(len(F)), 3)
    k = E[:, 0] * len(V) + E[:, 1]; s_ = np.argsort(k); ks = k[s_]; w = np.where(ks[1:] == ks[:-1])[0]; fa = fid[s_][w]; fb = fid[s_][w + 1]
    m = (L[fa] == L[fb]) & head[fa] & head[fb]
    G = sp.coo_matrix((np.ones(m.sum()), (fa[m], fb[m])), shape=(len(F), len(F))); n, cc = connected_components(G, directed=False)
    ca = np.bincount(cc[head], weights=ar[head], minlength=n); cnt = np.bincount(cc[head], minlength=n)
    small = (cnt > 0) & (ca < 0.05); big = (cnt > 0) & (ca >= 0.05) & (ca < 0.3)
    print(p, "head islands <0.05 mm2: %d (%.3f mm2)  0.05-0.3 mm2: %d" % (small.sum(), ca[small].sum(), big.sum()))
    ch = None
