import sys, time, numpy as np, cv2, r6, cyl, crop
import speed
at = np.array([float(x) for x in sys.argv[1].split(',')]); d = r6.load(sys.argv[2]); q = np.load(sys.argv[3]); out = sys.argv[4]
span = [float(x) for x in sys.argv[5].split(',')]
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 16.0)
cap = d['cap'][fid]; L = d['l'][fid]; cen = V[F].mean(1)
ax = cyl.Axis(q[:3], q[3:6], q[6]); t0 = (at - ax.a) @ ax.d
tm = time.time(); cp = cyl.CylProj(V, F, ax, t0 + span[0], t0 + span[1], 20, rmax=2.2 * q[6]); print('map s', round(time.time() - tm, 2), cp.R.shape)
Rn = cp.R; ok = cp.ids >= 0
vis = cv2.cvtColor(np.nan_to_num(np.clip((Rn - 0.5 * q[6]) / (1.5 * q[6]) * 255, 0, 255)).astype(np.uint8), cv2.COLOR_GRAY2BGR)
pal = np.array([[168,186,230],[16,14,14],[255,255,255],[51,204,255],[131,76,133]],np.uint8)
li = np.full(Rn.shape + (3,), 240, np.uint8); li[ok] = pal[L[cp.ids[ok]]]
for tt in range(int(span[0]), int(span[1]) + 1):
    y = int((span[1] - tt) * 20); cv2.line(vis, (0, y), (8, y), (0, 0, 255), 1); cv2.putText(vis, str(tt), (10, y + 4), 0, 0.3, (0, 0, 255), 1)
cv2.imwrite(out, np.concatenate([vis, li], 1))
