"""fit the wrist under a bangle stack as a cylinder; print radius vs axial position (whole frame).
usage: bangle_fit.py part.npz x z R"""
import sys, numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, 'r5'); import geo
S = 130/150; DZ = -0.8667
z = np.load(sys.argv[1]); v = (z['v'].astype(float) - [0, 0, DZ]) / S; f = z['f']; l = z['l']; c = v[f].mean(1)
x, zz, R = map(float, sys.argv[2:5]); DY = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
col = np.flatnonzero((np.abs(c[:, 0] - x) < 0.3) & (np.abs(c[:, 2] - zz) < 0.3)); p0 = c[col[np.argmin(c[col, 1])]]
near = np.flatnonzero(np.linalg.norm(c - p0 - [0, DY, 0], axis=1) < R); P = c[near]
cen = P.mean(0); U, s, Vt = np.linalg.svd(P - cen); d0 = Vt[0]
def res(q):
    d = np.array([np.cos(q[3]) * np.cos(q[4]), np.sin(q[3]) * np.cos(q[4]), np.sin(q[4])]); a = q[:3]
    w = P - a; r = np.linalg.norm(w - np.outer(w @ d, d), axis=1); return r - q[5]
best = None
for d in (d0, Vt[1], Vt[2]):
    th = np.arctan2(d[1], d[0]); ph = np.arcsin(np.clip(d[2], -1, 1))
    q = least_squares(res, np.r_[cen, th, ph, 2.5], loss='soft_l1', f_scale=0.2)
    if best is None or q.cost < best.cost: best = q
q = best.x; d = np.array([np.cos(q[3]) * np.cos(q[4]), np.sin(q[3]) * np.cos(q[4]), np.sin(q[4])]); a = q[:3]
print('front point', p0.round(2), 'axis dir', d.round(3), 'point', a.round(2), 'r %.2f' % q[5], 'cost %.1f' % best.cost)
w = c[near] - a; t = w @ d; r = np.linalg.norm(w - np.outer(t, d), axis=1)
for t0 in np.arange(np.floor(t.min()), t.max(), 0.4):
    k = (t >= t0) & (t < t0 + 0.4)
    if k.sum() < 20: continue
    print('t %5.1f n %5d  r p10 %.2f p50 %.2f p90 %.2f  lab %s' % (t0, k.sum(), *np.percentile(r[k], [10, 50, 90]), np.bincount(l[near][k], minlength=5)))
np.save('r5/bangle_%s_%s.npy' % (sys.argv[2], sys.argv[3]), np.r_[a, d, q[5]])
