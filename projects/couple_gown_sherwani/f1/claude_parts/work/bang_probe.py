import sys, numpy as np, cv2, r6, cyl, crop
import speed
part, at = sys.argv[1], [float(x) for x in sys.argv[2].split(',')]
R = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
d = r6.load(f'out/t4/{part}.npz')
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 12.0)
L = d['l'][fid]
ax = cyl.fit_axis(V, F, at, R, log=print)
cen = V[F].mean(1)
t, th, r = ax.coords(cen)
k = (np.abs(t) < 6) & (r < 2.2 * ax.r)
for t0 in np.arange(-5, 5, 0.3):
    m = k & (t >= t0) & (t < t0 + 0.3)
    if m.sum() < 20: continue
    print('t %5.1f n %5d r p10 %.2f p50 %.2f p90 %.2f lab %s' % (t0, m.sum(), *np.percentile(r[m], [10, 50, 90]), np.bincount(L[m], minlength=5)))
cp = cyl.CylProj(V, F, ax, -4, 4, 40)
Rn = cp.R; ok = cp.ids >= 0
vis = np.clip((Rn - np.nanpercentile(Rn, 2)) / (np.nanpercentile(Rn, 98) - np.nanpercentile(Rn, 2)) * 255, 0, 255)
vis = cv2.cvtColor(np.nan_to_num(vis).astype(np.uint8), cv2.COLOR_GRAY2BGR)
pal = np.array([[168,186,230],[16,14,14],[255,255,255],[51,204,255],[131,76,133]],np.uint8)
li = np.full(Rn.shape + (3,), 240, np.uint8); li[ok] = pal[L[cp.ids[ok]]]
cv2.imwrite(sys.argv[4], np.concatenate([vis, li], 0))
print('map', Rn.shape, 'r_ref', ax.r)
