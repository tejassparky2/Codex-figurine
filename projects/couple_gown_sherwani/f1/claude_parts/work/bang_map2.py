import sys, numpy as np, cv2, r6, cyl, crop, revaxis
import speed
part, at = sys.argv[1], np.array([float(x) for x in sys.argv[2].split(',')])
R = float(sys.argv[3]); out = sys.argv[4]
d = r6.load(f'out/t4/{part}.npz')
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 12.0)
cap = d['cap'][fid]; L = d['l'][fid]; cen = V[F].mean(1); N, A = r6.normals(V, F)
sel = np.flatnonzero(r6.ball(V, F, at, R, cen) & ~cap)
a, dd, wt, res = revaxis.fit(cen[sel], N[sel], A[sel])
W = cen[sel] - a; t = W @ dd; r = np.linalg.norm(W - np.outer(t, dd), axis=1)
rr = float(np.median(r[wt > 0.5]))
ax = cyl.Axis(a, dd, rr)
t, th, r = ax.coords(cen)
k = (np.abs(t) < 5) & (r < 2 * rr)
for t0 in np.arange(-4, 4, 0.25):
    m = k & (t >= t0) & (t < t0 + 0.25)
    if m.sum() < 10: continue
    print('t %5.2f n %5d r p10 %.2f p50 %.2f p90 %.2f lab %s cap %d' % (t0, m.sum(), *np.percentile(r[m], [10, 50, 90]), np.bincount(L[m], minlength=5), cap[m].sum()))
cp = cyl.CylProj(V, F, ax, -4, 4, 40, rmax=2 * rr)
Rn = cp.R; ok = cp.ids >= 0
lo, hi = np.nanpercentile(Rn, 2), np.nanpercentile(Rn, 98)
vis = cv2.cvtColor(np.nan_to_num(np.clip((Rn - lo) / (hi - lo) * 255, 0, 255)).astype(np.uint8), cv2.COLOR_GRAY2BGR)
pal = np.array([[168,186,230],[16,14,14],[255,255,255],[51,204,255],[131,76,133]],np.uint8)
li = np.full(Rn.shape + (3,), 240, np.uint8); li[ok] = pal[L[cp.ids[ok]]]; li[ok & cap[np.maximum(cp.ids,0)]] = (0,0,255)
cv2.imwrite(out, np.concatenate([vis, li], 1))
print('axis', a.round(2), dd.round(3), 'r', rr, 'map', Rn.shape)
