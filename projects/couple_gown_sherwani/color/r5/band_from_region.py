"""bangle band from a clean region: axis = least-present normal direction of the region faces; circle fit across it;
then report t / r of the region, and the faces of each given part inside [t0-PT, t1+PT] with r > rmin-PR.
usage: band_from_region.py region_part.npz region.npy out.npy [PT=0.05] [PR=0.15]"""
import sys, numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, '.'); import geo
S = 130/150; DZ = -0.8667
z = np.load(sys.argv[1]); v = (z['v'].astype(float) - [0, 0, DZ]) / S; f = z['f'].astype(np.int64); c = v[f].mean(1)
N, A = geo.normals(v, f); reg = np.load(sys.argv[2])
C = (N[reg] * A[reg, None]).T @ N[reg]; w_, V_ = np.linalg.eigh(C); d = V_[:, 0]
ctr = c[reg].mean(0); e1 = np.cross(d, [1, 0, 0] if abs(d[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
P = c[reg] - ctr; u = np.c_[P @ e1, P @ e2]
q = least_squares(lambda q: np.hypot(u[:, 0] - q[0], u[:, 1] - q[1]) - q[2], [0, 0, 3.0], loss='soft_l1', f_scale=0.2).x
a = ctr + q[0] * e1 + q[1] * e2; W = c[reg] - a; t = W @ d; r = np.linalg.norm(W - np.outer(t, d), axis=1)
print('axis', d.round(3), 'eig', (w_ / w_.sum()).round(3), 'point', a.round(2), 'circle r %.2f' % q[2])
print('region t %.2f..%.2f (p2/p98 %.2f..%.2f)  r p2 %.2f p50 %.2f p98 %.2f' % (t.min(), t.max(), *np.percentile(t, [2, 98]), *np.percentile(r, [2, 50, 98])))
np.save(sys.argv[3], np.r_[a, d, q[2]])
