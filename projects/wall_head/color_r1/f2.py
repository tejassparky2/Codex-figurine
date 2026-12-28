"""f2.py : after the zoom sheets: (1) the inner edge of both collar flaps is black up to the fold with the neck, (2) inside the mouth corners everything that turns away from the front is red (the front view already ended there; from 45 degrees a ragged skin patch showed)."""
import numpy as np, scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
W = 'projects/wall_head/color_r1/work/'; d = dict(np.load(W + 'a2d.npz')); v, f, l = d['v'], d['f'], d['l'].copy(); c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); a = np.linalg.norm(n, axis=1) / 2; N = n / (2 * a + 1e-12)[:, None]
e = np.sort(np.r_[f[:, :2], f[:, 1:], f[:, ::2]], 1); k = e[:, 0] * len(v) + e[:, 1]; fi = np.tile(np.arange(len(f)), 3)[np.argsort(k, kind='stable')].reshape(-1, 2); G = sp.csr_matrix((np.ones(len(fi)), (fi[:, 0], fi[:, 1])), (len(f),) * 2); G = G + G.T
sm = N.copy()
for i in range(12): sm = sm + G @ sm; sm /= np.linalg.norm(sm, axis=1)[:, None] + 1e-12
from scipy.spatial import cKDTree
for sx in (-1, 1):                  # flap edge = skin that looks towards the middle (the neck behind it looks forward), up to the fold
    z = (c[:, 0] * sx > 3) & (c[:, 0] * sx < 14) & (c[:, 2] < 15) & (c[:, 2] > 5.25); b = z & (l == 0) & (sm[:, 0] * -sx > .35); l[b] = 1
    near = z & (l == 0) & (N[:, 0] * -sx > .42); near[near] = cKDTree(c[b]).query(c[near])[0] < .7; l[near] = 1; print('collar', sx, 'black', a[b].sum().round(1), '+', a[near].sum().round(1), 'mm2')
M = np.array([2., 33.]); q = M - c[:, [0, 2]]; q /= np.linalg.norm(q, axis=1)[:, None]; inw = sm[:, 0] * q[:, 0] + sm[:, 2] * q[:, 1]; ax = np.abs(c[:, 0] - 2)
box = (c[:, 2] > 20) & (c[:, 2] < 36) & (c[:, 1] > -37) & (c[:, 1] < -18) & (ax > 5) & (ax < 13)
m = box & (l == 0) & (sm[:, 2] > -.12) & ~((c[:, 0] < -9.4) & (c[:, 2] > 34)) & (inw > .9 + .1 * ((8.5 - ax) / 3.5).clip(0, 1)) & (c[:, 2] < 34 + (ax - 8).clip(0, 4) * .45); print('mouth corners -> red', a[m].sum().round(1), 'mm2'); l[m] = 3          # the wall of the mouth looks at the mouth's middle; the line runs on the rounding of the lip
# crumbs under 0.6 mm2 of red / skin in the box join what is round them
st = l[fi[:, 0]] == l[fi[:, 1]]; _, p = cc(sp.csr_matrix((np.ones(st.sum()), (fi[st, 0], fi[st, 1])), (len(f),) * 2), directed=False); A = np.bincount(p, a); cr = (A[p] < 1.2) & box & (l != 1); print('crumbs', len(np.unique(p[cr])))
for _ in range(60):
    t = cr[fi]; e1 = fi[t[:, 0] & ~t[:, 1]]; e2 = fi[t[:, 1] & ~t[:, 0]][:, ::-1]; E = np.r_[e1, e2]
    if not len(E): break
    l[E[:, 0]] = l[E[:, 1]]; cr[E[:, 0]] = False
d['l'] = l; np.savez(W + 'a2f.npz', **d)
