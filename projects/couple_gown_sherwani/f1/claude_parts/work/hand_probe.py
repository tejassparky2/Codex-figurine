import sys, numpy as np, r6, crop, cyl
import speed
d = r6.load('out/t4/bride.npz'); q = np.load('work/axisR.npy'); at = np.array([-12.0, -17.5, 49.5])
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 14.0)
cen = V[F].mean(1); N, A = r6.normals(V, F); L = d['l'][fid]
ax = cyl.Axis(q[:3], q[3:6], q[6]); t, th, r = ax.coords(cen); t0 = (at - ax.a) @ ax.d
for tcut in (-2.05, -2.15):
    for R in (6, 8, 10):
        sel = (t - t0 < tcut) & (np.linalg.norm(cen - (ax.a + (t0 - 4) * ax.d), axis=1) < R)
        comp, n = r6.components(F, sel)
        idx = np.flatnonzero(sel); ar = np.bincount(comp[idx], A[idx], n)
        # the component touching the wall plane near the axis
        near = idx[(t[idx] - t0 > tcut - 0.3) & (r[idx] < 3.2)]
        ks = np.unique(comp[near])
        print(f'tcut {tcut} R {R}: comps {n}, wall comps {[ (int(k), round(float(ar[k]),1)) for k in ks]}, biggest {np.sort(ar)[-4:].round(1)}')
