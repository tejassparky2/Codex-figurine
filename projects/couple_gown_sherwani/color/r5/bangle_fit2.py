"""wrist axis under a bangle stack from the normals (axis = least-present normal direction), then a circle fit in the
plane across it. Prints radius vs axial position. usage: bangle_fit2.py part.npz x z R DY out.npy"""
import sys, numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, 'r5'); import geo
S = 130/150; DZ = -0.8667
z = np.load(sys.argv[1]); v = (z['v'].astype(float) - [0, 0, DZ]) / S; f = z['f']; l = z['l']; c = v[f].mean(1)
N, A = geo.normals(v, f)
x, zz, R, DY = map(float, sys.argv[2:6])
col = np.flatnonzero((np.abs(c[:, 0] - x) < 0.3) & (np.abs(c[:, 2] - zz) < 0.3)); p0 = c[col[np.argmin(c[col, 1])]]
ctr = p0 + [0, DY, 0]; near = np.flatnonzero(np.linalg.norm(c - ctr, axis=1) < R)
C = (N[near] * A[near, None]).T @ N[near]; w_, V_ = np.linalg.eigh(C); d = V_[:, 0]
print('front', p0.round(2), 'axis', d.round(3), 'eig', (w_ / w_.sum()).round(3))
e1 = np.cross(d, [1, 0, 0] if abs(d[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
P = c[near] - ctr; u = np.c_[P @ e1, P @ e2]
q = least_squares(lambda q: np.hypot(u[:, 0] - q[0], u[:, 1] - q[1]) - q[2], [0, 0, 2.8], loss='soft_l1', f_scale=0.2).x
a = ctr + q[0] * e1 + q[1] * e2
print('axis point', a.round(2), 'r %.2f' % q[2])
W = c - a; t = W @ d; r = np.linalg.norm(W - np.outer(t, d), axis=1)
k0 = np.flatnonzero((np.abs(t) < 6) & (r < 5) & (np.linalg.norm(c - a, axis=1) < 8))
for t0 in np.arange(-6, 6, 0.4):
    k = k0[(t[k0] >= t0) & (t[k0] < t0 + 0.4)]
    if len(k) < 20: continue
    print('t %5.1f n %5d  r p10 %.2f p50 %.2f p90 %.2f  lab %s' % (t0, len(k), *np.percentile(r[k], [10, 50, 90]), np.bincount(l[k], minlength=5)))
np.save(sys.argv[6], np.r_[a, d, q[2]])
