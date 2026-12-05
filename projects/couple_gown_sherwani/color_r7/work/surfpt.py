"""surface point seen along a view dir: surfpt.py part.npz X,Z [dir=0,1,0] -> nearest-to-camera point with that x,z"""
import sys, numpy as np
sys.path.insert(0, '.')
import r6
d = r6.load(sys.argv[1]); x, z = [float(t) for t in sys.argv[2].split(',')]
V, F = d['v'], d['f']; cen = V[F].mean(1)
m = (np.abs(cen[:, 0] - x) < 0.05) & (np.abs(cen[:, 2] - z) < 0.05)
j = np.flatnonzero(m); k = j[np.argmin(cen[j, 1])]
print(np.round(cen[k], 3).tolist(), 'label', int(d['l'][k]), 'prot', bool(d['protect'][k]))
