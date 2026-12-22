"""how much of the boy's stub the new piece grips, and that it goes on straight from behind"""
import numpy as np, arm_pieces as A
z = np.load(A.O / 'boy_arm.npz'); g = A.Grid((-38, 0, 0, 28, 54, 80)); p = g.inside(z['v'].astype(float), z['f'].astype(np.int64)); V, F, L = A.PARTS['boy']; b = g.inside(V, F); d = g.inside(*A.PARTS['dad'][:2]); G = A.G
print('overlap mm3 boy %.3f dad %.3f' % ((p & b).sum() * G ** 3, (p & d).sum() * G ** 3), 'pull back hits', [int((p[:, :-k] & (b | d)[:, k:]).sum()) for k in (3, 10, 30, 60, 120)])
C = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(n, axis=1) / 2; n /= 2 * ar[:, None] + 1e-12; m = (L == 0) & (C[:, 0] > -37) & (C[:, 2] < 72) & (C[:, 2] > 55) & (C[:, 1] > 3.5); C, n, ar = C[m], n[m], ar[m]
def at(q, o): i = ((q - [-38, 0, 54]) / G).round().astype(int); i = np.clip(i, 0, np.array(o.shape) - 1); return o[tuple(i.T)]
grip = at(C + n * .5, p) & at(C + n * .9, p); dad = at(C + n * .5, d) | at(C + n * 1.0, d) | at(C + n * 1.4, d)
for y0, y1 in ((4, 6), (6, 8), (8, 10), (10, 12)):
    k = (C[:, 1] >= y0) & (C[:, 1] < y1); print('stub y %d-%d: %4.1f mm2, gripped %3.0f %%, dad in the way %3.0f %%, sleeve or thin wall %3.0f %%' % (y0, y1, ar[k].sum(), 100 * ar[k & grip].sum() / ar[k].sum(), 100 * ar[k & ~grip & dad].sum() / ar[k].sum(), 100 * ar[k & ~grip & ~dad].sum() / ar[k].sum()))
