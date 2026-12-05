import sys, numpy as np, r6, crop, revaxis, cyl
import speed
at = np.array([float(x) for x in sys.argv[1].split(',')]); d = r6.load(sys.argv[2]); q = np.load(sys.argv[3])
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 12.0)
cap = d['cap'][fid]; L = d['l'][fid]; cen = V[F].mean(1); N, A = r6.normals(V, F)
ax = cyl.Axis(q[:3], q[3:6], q[6]); t, th, r = ax.coords(cen); t0 = (at - ax.a) @ ax.d
fh = revaxis.first_hit(t, th, r, 0.05, np.radians(5), 0.15) & (r < 2 * q[6]) & ~cap
for tt in np.arange(t0 - 3.5, t0 + 3.5, 0.1):
    m = fh & (t >= tt) & (t < tt + 0.1)
    if m.sum() < 5: print('t %5.2f -' % (tt - t0)); continue
    cov = len(np.unique(np.floor((th[m] + np.pi) / np.radians(10)))) / 36
    print('t %5.2f n %4d cov %.2f r p10 %.2f p50 %.2f p90 %.2f lab %s' % (tt - t0, m.sum(), cov, *np.percentile(r[m], [10, 50, 90]), np.bincount(L[m], minlength=5)))
