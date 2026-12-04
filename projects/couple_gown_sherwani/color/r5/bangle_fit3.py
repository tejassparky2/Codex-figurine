"""wrist axis under a bangle stack: q = centroid - RG * normal lands on the axis for tube faces; a trimmed line fit
through q gives the axis. Prints radius vs axial position (lab counts). usage: bangle_fit3.py part.npz x z R DY RG out.npy"""
import sys, numpy as np
sys.path.insert(0, 'r5'); import geo
S = 130/150; DZ = -0.8667
z = np.load(sys.argv[1]); v = (z['v'].astype(float) - [0, 0, DZ]) / S; f = z['f']; l = z['l']; c = v[f].mean(1)
N, A = geo.normals(v, f)
x, zz, R, DY, RG = map(float, sys.argv[2:7])
col = np.flatnonzero((np.abs(c[:, 0] - x) < 0.3) & (np.abs(c[:, 2] - zz) < 0.3)); p0 = c[col[np.argmin(c[col, 1])]]
ctr = p0 + [0, DY, 0]; near = np.flatnonzero(np.linalg.norm(c - ctr, axis=1) < R)
Q = c[near] - RG * N[near]; keep = np.ones(len(Q), bool)
for it in range(8):
    m0 = Q[keep].mean(0); _, _, Vt = np.linalg.svd(Q[keep] - m0, full_matrices=False); d = Vt[0]
    W = Q - m0; dist = np.linalg.norm(W - np.outer(W @ d, d), axis=1)
    keep = dist < max(np.percentile(dist, 50), 0.3)
a = m0; print('front', p0.round(2), 'axis', d.round(3), 'point', a.round(2), 'kept %d/%d, line rms %.2f' % (keep.sum(), len(Q), np.sqrt((dist[keep] ** 2).mean())))
W = c - a; t = W @ d; r = np.linalg.norm(W - np.outer(t, d), axis=1)
k0 = np.flatnonzero((np.abs(t) < 6) & (r < 5))
for t0 in np.arange(-6, 6, 0.4):
    k = k0[(t[k0] >= t0) & (t[k0] < t0 + 0.4)]
    if len(k) < 20: continue
    print('t %5.1f n %5d  r p10 %.2f p50 %.2f p90 %.2f  lab %s' % (t0, len(k), *np.percentile(r[k], [10, 50, 90]), np.bincount(l[k], minlength=5)))
np.save(sys.argv[7], np.r_[a, d, 0])
