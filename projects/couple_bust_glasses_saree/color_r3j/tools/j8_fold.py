"""r3j label-only patch (no cuts, so it also runs on a later bride mesh such as r3k's): the skin rim on the saree behind her hand, seen from yaw +30 in the
couple, is the edge of her torso's glue face towards his kurta, which was still skin -> the front part of that glue face is saree; plus the named crumbs -> the colour round them.
usage: j8_fold.py IN_bride.npz OUT_bride.npz"""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
CRUMBS = [(41.7, -41.5, 63.0), (51.6, -40.6, 41.9), (47.9, -38.2, 35.0), (22.1, 6.3, 65.0), (22.0, 7.0, 64.8), (21.2, 6.4, 64.2), (31.5, 9.5, 71.2), (24.0, 6.7, 66.6)]
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); L[z["brush_gold"].astype(bool)] = 6; L0 = L.copy(); cap = z["cap"].astype(bool)
T = V[F]; C = T.mean(1); A = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); N = "skin black white brown purple orange gold red".split()
e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); k = e[:, 0] * (len(V) + 1) + e[:, 1]; fi = np.tile(np.arange(len(F)), 3); o = np.argsort(k, kind="stable"); k, fi = k[o], fi[o]; q = k[1:] == k[:-1]; a, b = fi[:-1][q], fi[1:][q]
s = L[a] == L[b]; n, c = connected_components(coo_matrix((np.ones(s.sum()), (a[s], b[s])), shape=(len(F),) * 2), directed=False); ar = np.bincount(c, A); cf = np.bincount(c, A * cap) / np.maximum(ar, 1e-12)
cen = np.stack([np.bincount(c, A * C[:, i]) / np.maximum(ar, 1e-12) for i in range(3)], 1); lab = np.zeros(n, int); lab[c] = L
def around(i): m = c == i; nb = np.r_[L0[b[m[a] & ~m[b]]], L0[a[m[b] & ~m[a]]]]; return m, int(np.bincount(nb).argmax())
# her torso's glue face beside his kurta (her hand's glue face ends at x -4.3; the midriff skin at the back starts at y > 15)
m = (L == 0) & (C[:, 0] > -2.95) & (C[:, 0] < 18) & (C[:, 1] > -5) & (C[:, 1] < 8) & (C[:, 2] > 22) & (C[:, 2] < 48) & (cap | ((C[:, 2] > 27) & (C[:, 1] < 4)))
L[m] = 4; print("glue face rim skin -> purple", round(A[m].sum(), 1), "mm2, of it cap", round(A[m & cap].sum(), 1))
for p in CRUMBS:
    j = np.flatnonzero((np.linalg.norm(cen - p, axis=1) < 0.35) & (ar > 0.1) & (ar < 8))
    for i in j: m, t = around(i); L[m] = t; print("crumb", p, N[lab[i]], "->", N[t], round(ar[i], 2))
    if not len(j): print("crumb", p, "not there")
g = L == 6; l = L.astype(z["l"].dtype); l[g] = 4; z["l"] = l; z["brush_gold"] = g; np.savez(sys.argv[2], **z); print("changed", round(A[L != L0].sum(), 2), "mm2,", (L != L0).sum(), "faces; not glue face:", round(A[(L != L0) & ~cap].sum(), 2))
