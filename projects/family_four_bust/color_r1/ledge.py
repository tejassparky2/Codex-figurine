"""ledge.py IN.npz OUT.npz: black or white that ran from the eyeball onto the TOP of the lower lid (faces up, in front of the eyeball) becomes skin."""
import sys, numpy as np
I, O = sys.argv[1:3]; z = np.load(I); v = z['v'].astype(float); f = z['f'].astype(np.int64); l = z['l'].copy()
a = v[f]; N = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); ar = .5 * np.linalg.norm(N, axis=1); vn = np.zeros_like(v); [np.add.at(vn, f[:, k], N) for k in range(3)]
for _ in range(2):                                                   # two rounds of smoothing: the lid, not one triangle
    fn = vn[f].sum(1); fn *= (ar / np.maximum(np.linalg.norm(fn, axis=1), 1e-12))[:, None]; vn[:] = 0; [np.add.at(vn, f[:, k], fn) for k in range(3)]
nz = fn[:, 2] / np.maximum(np.linalg.norm(fn, axis=1), 1e-12); c = a.mean(1); tot = 0
for n, (x, y, h) in dict(mR=(19.6, -20.58, 91.52), mL=(29.31, -19.68, 93.12), oR=(-64.59, -26.86, 98.08), oL=(-53.84, -25.19, 98.88), sR=(63.98, -22.49, 65.28), sL=(73.57, -22.87, 65.76), fR=(-20.86, -8.35, 105.76), fL=(-8.99, -6.29, 105.6)).items():
    q = (abs(c[:, 0] - x) < 1.8) & (abs(c[:, 1] - y) < 2.5) & (c[:, 2] < h - .45) & (c[:, 2] > h - 2.4) & np.isin(l, (1, 2)) & (nz > .35) & (np.ptp(a[:, :, 2], axis=1) < .2); print(n, '%.3f mm2' % ar[q].sum()); l[q] = 0
np.savez(O, v=z['v'], f=z['f'], l=l)
