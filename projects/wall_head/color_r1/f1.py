"""f1.py : named repairs after tex_cut: hidden underside takes the colour of the edge above it, the white sliver on the left lid -> black, the red corner of the last tooth -> white; prints every piece."""
import numpy as np, scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc; from scipy.spatial import cKDTree
W = 'projects/wall_head/color_r1/work/'; d = dict(np.load(W + 'a1.npz')); v, f, l = d['v'], d['f'], d['l'].copy(); c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); a = np.linalg.norm(n, axis=1) / 2; nz = n[:, 2] / (2 * a + 1e-12)
e = np.sort(np.r_[f[:, :2], f[:, 1:], f[:, ::2]], 1); k = e[:, 0] * len(v) + e[:, 1]; o = np.argsort(k, kind='stable'); fi = np.tile(np.arange(len(f)), 3)[o].reshape(-1, 2)
def pieces():
    s = l[fi[:, 0]] == l[fi[:, 1]]; _, p = cc(sp.csr_matrix((np.ones(s.sum()), (fi[s, 0], fi[s, 1])), (len(f),) * 2), directed=False); return p, np.bincount(p, a)
bot = (nz < -.9) & (c[:, 2] < 5.9) & (c[:, 2] > 4.7) & (abs(c[:, 0]) < 22); side = (~bot) & (c[:, 2] < 8) & (abs(c[:, 0]) < 26) & (nz > -.7); T = cKDTree(c[side]); l[bot] = l[side][T.query(c[bot], workers=-1)[1]]
p, A = pieces()
for q in np.argsort(-A)[:26]: m = p == q; print('skin black white red'.split()[l[np.flatnonzero(m)[0]]], round(A[q], 2), np.average(c[m], axis=0, weights=a[m]).round(1), 'x', c[m, 0].min().round(1), c[m, 0].max().round(1))
for sx in (-1, 1):                      # white that does not lie on the eyeball = lid rim -> black (ball fitted to the big white piece of each eye)
    big = max((q for q in range(len(A)) if A[q] > 40 and l[np.flatnonzero(p == q)[0]] == 2 and np.average(c[p == q, 2]) > 45 and np.average(c[p == q, 0]) * sx > 0), key=lambda q: A[q]); q = c[p == big]
    B = np.c_[2 * q, np.ones(len(q))]; x = np.linalg.lstsq(B, (q**2).sum(1), rcond=None)[0]; r = np.sqrt(x[3] + (x[:3]**2).sum()); m = (l == 2) & (c[:, 2] > 44) & (c[:, 0] * sx > 3); D = np.linalg.norm(c - x[:3], axis=1) - r
    N = n / (2 * a + 1e-12)[:, None]; face = ((c - x[:3]) / np.linalg.norm(c - x[:3], axis=1)[:, None] * N).sum(1); dots = np.isin(p, [k for k in range(len(A)) if 8 < A[k] < 12]); bad = m & ~dots & (c[:, 2] > 53.2) & ((abs(D) > .35) | (face < .5)); print('eye', sx, 'ball', x[:3].round(1), 'r', r.round(2), 'fit', np.abs(D[p == big]).mean().round(3), 'off the ball', bad.sum(), a[bad].sum().round(2), 'mm2'); l[bad] = 1
d['l'] = l; np.savez(W + 'a2.npz', **d)
