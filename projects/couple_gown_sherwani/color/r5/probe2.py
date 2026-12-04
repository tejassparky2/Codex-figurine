"""front-most surface along vertical lines (whole frame) on a part npz: z, y, label, normal y. usage: probe2.py part.npz x z0 z1 [x ...]"""
import sys, numpy as np
sys.path.insert(0, 'r5'); import geo
S = 130/150; DZ = -0.8667
z = np.load(sys.argv[1]); v = (z['v'].astype(float) - [0, 0, DZ]) / S; f = z['f']; l = z['l']; c = v[f].mean(1)
N, A = geo.normals(v, f); z0, z1 = float(sys.argv[3]), float(sys.argv[4])
for xs in sys.argv[2:3] + sys.argv[5:]:
    x = float(xs); print('x', x)
    m = (np.abs(c[:, 0] - x) < 0.12) & (c[:, 2] > z0) & (c[:, 2] < z1)
    idx = np.flatnonzero(m)
    for zz in np.arange(z0, z1, 0.25):
        k = idx[np.abs(c[idx, 2] - zz) < 0.12]
        if not len(k): continue
        o = k[np.argsort(c[k, 1])][:3]
        print('  z %6.2f ' % zz + ' | '.join('y %6.2f l%d ny %+.2f' % (c[j, 1], l[j], N[j, 1]) for j in o))
