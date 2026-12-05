"""3D points under pixels of a v7 tile: pick.py part.npz "X,Y,Z,HALF" YAW W "px,py" ["px,py" ...]  (tile-relative pixels)"""
import sys, numpy as np
sys.path.insert(0, '.')
from look import Look
z = np.load(sys.argv[1]); V, F, L = z['v'], z['f'], z['l']
q = [float(t) for t in sys.argv[2].split(',')]; yaw = float(sys.argv[3]); W = int(sys.argv[4])
lk = Look(V, F, L); ids, cam = lk.ids(q[:3], q[3], yaw, 0, W)
for s in sys.argv[5:]:
    x, y = [int(t) for t in s.split(',')]
    f = int(ids[y, x])
    if f < 0: print(s, 'background'); continue
    c = V[F[f]].mean(0); n = np.cross(V[F[f]][1] - V[F[f]][0], V[F[f]][2] - V[F[f]][0]); n /= np.linalg.norm(n)
    print(s, 'face', f, 'cen', np.round(c, 3).tolist(), 'n', np.round(n, 2).tolist(), 'lab', int(L[f]), 'prot', bool(z['protect'][f]))
