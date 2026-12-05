import sys, numpy as np, r6, crop, revaxis, cyl
import speed
at = np.array([float(x) for x in sys.argv[1].split(',')]); d = r6.load(sys.argv[2])
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 12.0)
cap = d['cap'][fid]; L = d['l'][fid]; cen = V[F].mean(1); N, A = r6.normals(V, F)
a, dd, rr, inf = revaxis.fit_limb(cen, N, A, at, ~cap, log=print)
print('axis', a.round(3), dd.round(3), round(rr, 3), inf)
ax = cyl.Axis(a, dd, rr); t, th, r = ax.coords(cen); t0 = (at - a) @ dd
fh = revaxis.first_hit(t, th, r, 0.05, np.radians(5), 0.15) & (r < 2 * rr) & ~cap
nd = N @ dd
for tt in np.arange(t0 - 3.5, t0 + 3.0, 0.1):
    m = fh & (t >= tt) & (t < tt + 0.1)
    w = (np.abs(t - tt - 0.05) < 0.05) & (np.abs(nd) > 0.7) & (r < 2 * rr) & ~cap
    if m.sum() < 5: print('t %5.2f -' % (tt - t0)); continue
    cov = len(np.unique(np.floor((th[m] + np.pi) / np.radians(10)))) / 36
    print('t %5.2f n %4d cov %.2f r p10 %.2f p50 %.2f p90 %.2f wall+ %5.2f wall- %5.2f lab %s' % (tt - t0, m.sum(), cov, *np.percentile(r[m], [10, 50, 90]), A[w & (nd > 0)].sum(), A[w & (nd < 0)].sum(), np.bincount(L[m], minlength=5)))
