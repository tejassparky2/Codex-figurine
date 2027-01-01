"""eye_crumbs.py IN OUT : specks under .2 mm2 round the eight eyes and the red dot take the colour round them; the red dot becomes a true circle again"""
import sys, numpy as np; sys.path[:0] = ['scripts', '.', 'scripts/qa', 'scripts/auto']
from tex_cut import crumbs
z = dict(np.load(sys.argv[1])); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int); C = V[F].mean(1); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
E = [(-64.3, 98.3), (-53, 99.1), (-21, 105.4), (-8.6, 105.6), (20, 90.7), (30.3, 92), (64, 65), (74.2, 65.2), (24.6, 95.9)]
k = np.flatnonzero((C[:, 1] < 0) & (np.min([np.hypot(C[:, 0] - x, C[:, 2] - h) for x, h in E], 0) < 4.6)); f = F[k]
e = np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1); t = np.tile(np.arange(len(k)), 3); q = e[:, 0] * len(V) + e[:, 1]; o = np.argsort(q); s = q[o][1:] == q[o][:-1]; a, b = t[o][:-1][s], t[o][1:][s]
el = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)[o][:-1][s]; n = crumbs(L[k].copy(), ar[k], a, b, el, .2); print('specks', round(ar[k][n != L[k]].sum(), 2), 'mm2', (n != L[k]).sum(), 'triangles'); nz = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]); nz = nz[:, 2] / np.maximum(np.linalg.norm(nz, axis=1), 1e-20); u = (n == 2) & (nz < -.35) & (C[k][:, 2] > 55); n[u] = 1; print('underside of the lashes', round(ar[k][u].sum(), 2), 'mm2')
z['l'][k] = n; np.savez(sys.argv[2], **z)
