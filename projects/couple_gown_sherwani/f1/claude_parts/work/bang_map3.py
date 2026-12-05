import sys, numpy as np, cv2, r6, cyl, crop
import speed
part, at = sys.argv[1], np.array([float(x) for x in sys.argv[2].split(',')])
q = np.load(sys.argv[3]); out = sys.argv[4]
d = r6.load(f'out/t4/{part}.npz')
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 12.0)
cap = d['cap'][fid]; L = d['l'][fid]; cen = V[F].mean(1)
ax = cyl.Axis(q[:3], q[3:6], 2.5)
t0 = (at - ax.a) @ ax.d
t, th, r = ax.coords(cen)
k = (np.abs(t - t0) < 4) & (r < 5)
for tt in np.arange(t0 - 3, t0 + 3, 0.2):
    m = k & (t >= tt) & (t < tt + 0.2)
    if m.sum() < 10: continue
    print('t %5.2f n %5d r p10 %.2f p50 %.2f p90 %.2f cap %d' % (tt - t0, m.sum(), *np.percentile(r[m], [10, 50, 90]), cap[m].sum()))
cp = cyl.CylProj(V, F, ax, t0 - 3, t0 + 3, 25, rmax=4.5)
Rn = cp.R; ok = cp.ids >= 0
lo, hi = np.nanpercentile(Rn, 2), np.nanpercentile(Rn, 98)
vis = cv2.cvtColor(np.nan_to_num(np.clip((Rn - lo) / (hi - lo) * 255, 0, 255)).astype(np.uint8), cv2.COLOR_GRAY2BGR)
pal = np.array([[168,186,230],[16,14,14],[255,255,255],[51,204,255],[131,76,133]],np.uint8)
li = np.full(Rn.shape + (3,), 240, np.uint8); li[ok] = pal[L[cp.ids[ok]]]; li[ok & cap[np.maximum(cp.ids,0)]] = (0,0,255)
cv2.imwrite(out, np.concatenate([vis, li], 1))
print('map', Rn.shape)
