"""hem.py IN OUT : the shirt hem runs on over the patch where the old wrist sat (profile copied from both sides), then the hem line is cut straight"""
import sys, numpy as np
from pathlib import Path
R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / 'scripts')]
from qa_az import render as RD
d = np.load(sys.argv[1]); V = d['v'].astype(float); F = d['f'].astype(np.int64); E = RD.EmbreeIds(V, F)
X0, Z0 = 11., 61.                                             # view from behind: u = X0 - x, v = z - Z0
line = lambda u: np.interp(u, [-1.4, 2.9], [1.13, 1.22])
def ysurf(u, h):                                              # outer (back) surface at u, height h above the hem line
    u, h = np.broadcast_arrays(np.asarray(u, float), np.asarray(h, float)); o = np.c_[X0 - u.ravel(), np.full(u.size, 60.), Z0 + (h + line(u)).ravel()]; p, t = E.cast(o, np.repeat([[0., -1, 0]], len(o), 0)); return (60 - t).reshape(u.shape)
hs = np.arange(-.4, 2.0, .04); L = np.median(ysurf(np.array([-1.5, -1.4, -1.3, -1.2])[:, None], hs[None]), 0); Q = np.median(ysurf(np.array([3.05, 3.15, 3.25, 3.35])[:, None], hs[None]), 0); L -= L[1]; Q -= Q[1]
u = X0 - V[:, 0]; h = V[:, 2] - Z0 - line(u); m = np.flatnonzero((u > -.95) & (u < 2.95) & (h > -.02) & (h < 1.9) & (V[:, 1] > 4) & (V[:, 1] < 14)); y0 = ysurf(u[m], h[m]); m = m[np.abs(y0 - V[m, 1]) < .25]
t = np.clip((u[m] + .95) / 3.9, 0, 1); base = ysurf(u[m], np.full(len(m), -.36)); prof = (1 - t) * np.interp(h[m], hs, L) + t * np.interp(h[m], hs, Q); s = np.clip((h[m] - 1.0) / .9, 0, 1); s = s * s * (3 - 2 * s); new = base + prof
print('points', len(m), 'hem step mm', round(float(L.max()), 2), round(float(Q.max()), 2)); V[m, 1] = np.where(np.isfinite(new), new * (1 - s) + V[m, 1] * s, V[m, 1])
np.savez(sys.argv[2], **{k: (V.astype('f4') if k == 'v' else d[k]) for k in d.files})
