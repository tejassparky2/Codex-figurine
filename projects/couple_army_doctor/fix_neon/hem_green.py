"""Pause 1 (7.77 mm) needs green to start >= 8.27 mm. After the crease snap his trouser hem dipped to 8.06 mm on the shoe:
exact straight cut at z 8.30, green below -> black (shoe). fixed6.npz -> fixed7.npz"""
import numpy as np, trimesh
SKIN, BLACK, WHITE, GREEN, YELLOW = range(5)
z = np.load('fixed6.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
A0 = trimesh.Trimesh(V, F, process=False).area
ZC = 8.30
s = V[:, 2] - ZC; s = np.where(np.abs(s) < 1e-4, 1e-4, s)
elig = (L == GREEN) & (V[F][:, :, 2].min(1) < ZC + 0.5)
ins = s < 0; inF = ins[F]; cand = np.flatnonzero(inF.any(1) & ~inF.all(1)); full = np.flatnonzero(inF.all(1) & elig)
L[full] = BLACK; newV, key = [], {}
def cut(i, j):
    k = (min(i, j), max(i, j))
    if k not in key: t = s[i] / (s[i] - s[j]); key[k] = len(V) + len(newV); newV.append(V[i] + t * (V[j] - V[i]))
    return key[k]
keep = np.ones(len(F), bool); addF, addL = [], []
for fi in cand:
    tri = F[fi]; iv = ins[tri]; keep[fi] = False
    lone = np.flatnonzero(iv) if iv.sum() == 1 else np.flatnonzero(~iv)
    k0 = int(lone[0]); v0, v1, v2 = tri[k0], tri[(k0 + 1) % 3], tri[(k0 + 2) % 3]
    p01, p02 = cut(v0, v1), cut(v0, v2); lone_in = bool(iv[k0])
    for t3, inside in [((v0, p01, p02), lone_in), ((p01, v1, v2), not lone_in), ((p01, v2, p02), not lone_in)]:
        addF.append(t3); addL.append(BLACK if (inside and elig[fi]) else L[fi])
V = np.vstack([V, np.array(newV)]); F = np.vstack([F[keep], np.array(addF, np.int64)]); L = np.r_[L[keep], np.array(addL, int)]
m = trimesh.Trimesh(V, F, process=False); _, cnt = np.unique(np.sort(m.edges, 1), axis=0, return_counts=True)
g = L == GREEN; print('green now starts at %.2f mm; green -> black below %.2f: %.3f mm2; open edges %d' % (V[F[g]][:, :, 2].min(), ZC, m.area_faces[(L == BLACK) & (m.triangles_center[:, 2] < ZC)].sum() - 0, (cnt != 2).sum()))
assert abs(m.area - A0) < 1e-6 * A0 and (cnt != 2).sum() == 0
np.savez('fixed7.npz', v=V, f=F.astype(np.int32), l=L.astype('u1'))
