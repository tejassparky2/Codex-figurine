"""c1_clean.py IN OUT: in the face/glasses box, one-colour islands < MAXA mm2 that are NOT protected (eye designs keep their
catchlight / iris) take the colour they share the most edge with: dark texture blobs on the glasses rims -> grey, grey flecks on the brows -> black."""
import sys, numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
MAXA = 3.0; BOX = (-18, 18, -32, -4, 108, 136)
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); pr = z["protect"].astype(bool)
C = V[F].mean(1); x0, x1, y0, y1, z0, z1 = BOX
inb = (C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0) & (C[:, 1] < y1) & (C[:, 2] > z0) & (C[:, 2] < z1)
A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
fa = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); fa.sort(1); ix = np.tile(np.arange(len(F)), 3)
k = fa[:, 0] * len(V) + fa[:, 1]; o = np.argsort(k, kind="stable"); s = k[o]; e = np.where(s[1:] == s[:-1])[0]; a, b = ix[o][e], ix[o][e + 1]
ln = np.linalg.norm(V[fa[o][e][:, 0]] - V[fa[o][e][:, 1]], axis=1)
tot = 0
for it in range(6):
    m = L[a] == L[b]; n, cc = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(F),) * 2), directed=False)
    ar = np.bincount(cc, A); anyp = np.bincount(cc, pr.astype(float)) > 0; allin = np.bincount(cc, (~inb).astype(float)) == 0
    sm = (ar[cc] < MAXA) & ~anyp[cc] & allin[cc]
    if not sm.any(): break
    q = L[a] != L[b]; B = np.zeros((n, 8)); np.add.at(B, (cc[a[q]], L[b[q]]), ln[q]); np.add.at(B, (cc[b[q]], L[a[q]]), ln[q])
    L[sm] = B.argmax(1)[cc][sm]; tot += int(sm.sum())
print("faces relabelled", tot)
z["l"] = L.astype(np.int16); np.savez(sys.argv[2], **z)
