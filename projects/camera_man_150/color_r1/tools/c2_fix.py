"""c2_fix.py IN OUT: (1) black pieces on the glasses by the nose (nose pads / bridge, x -6..6, z 113-123) -> grey;
(2) shirt/jeans pieces < 6 mm2 inside the camera box -> black (lens glass); (3) black pieces < 4 mm2 on the jeans (z 8-60) -> neighbour."""
import sys, numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); pr = z["protect"].astype(bool)
C = V[F].mean(1); A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
fa = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); fa.sort(1); ix = np.tile(np.arange(len(F)), 3)
k = fa[:, 0] * len(V) + fa[:, 1]; o = np.argsort(k, kind="stable"); s = k[o]; e = np.where(s[1:] == s[:-1])[0]; a, b = ix[o][e], ix[o][e + 1]
ln = np.linalg.norm(V[fa[o][e][:, 0]] - V[fa[o][e][:, 1]], axis=1)
def comps():
    m = L[a] == L[b]; n, cc = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(F),) * 2), directed=False)
    ar = np.bincount(cc, A); cx = np.bincount(cc, A * C[:, 0]) / ar; cz = np.bincount(cc, A * C[:, 2]) / ar; cy = np.bincount(cc, A * C[:, 1]) / ar
    q = L[a] != L[b]; B = np.zeros((n, 8)); np.add.at(B, (cc[a[q]], L[b[q]]), ln[q]); np.add.at(B, (cc[b[q]], L[a[q]]), ln[q])
    return cc, ar, cx, cy, cz, B
cc, ar, cx, cy, cz, B = comps(); anyp = np.bincount(cc, pr.astype(float)) > 0; lab = np.bincount(cc, L.astype(float) * 0 + 1); lc = np.zeros(len(ar), int); lc[cc] = L
g = (lc == 1) & (np.abs(cx) < 4) & (cz > 113) & (cz < 121) & (ar < 16) & ~anyp; L[g[cc]] = 3; n1 = int(g[cc].sum())
cam = np.isin(lc, [4, 5]) & (ar < 6) & (np.abs(cx) < 14) & (cz > 70) & (cz < 92) & (B[:, 1] + B[:, 3] > 0.6 * B.sum(1)); L[cam[cc]] = 1; n2 = int(cam[cc].sum())
cc, ar, cx, cy, cz, B = comps(); lc = np.zeros(len(ar), int); lc[cc] = L
j = (lc == 1) & (ar < 80) & (cz > 12) & (cz < 58) & (B[:, 5] > 0.4 * B.sum(1)); L[j[cc]] = 5; n3 = int(j[cc].sum())
print("glasses black->grey", n1, " lens ->black", n2, " jeans flecks", n3)
z["l"] = L.astype(np.int16); np.savez(sys.argv[2], **z)
