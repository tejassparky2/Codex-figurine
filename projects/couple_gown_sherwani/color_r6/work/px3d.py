"""pixel -> 3D point: px3d.py dir X Y Z HALF YAW W  px,py [px,py ...]  (Look camera, both parts)"""
import sys; sys.path.insert(0, '.')
import numpy as np
from look import Look
a = sys.argv; d = a[1]
zb = np.load(d + '/bride.npz'); zg = np.load(d + '/groom.npz'); nb = len(zb['f'])
V = np.concatenate([zb['v'], zg['v']]); F = np.concatenate([zb['f'], zg['f'] + len(zb['v'])]); L = np.concatenate([zb['l'], zg['l']])
lk = Look(V, F, L); p = [float(x) for x in a[2:5]]; half = float(a[5]); yaw = float(a[6]); W = int(a[7])
ids, cam = lk.ids(p, half, yaw, 0, W)
for q in a[8:]:
    x, y = [int(v) for v in q.split(',')]
    f = ids[y, x]
    print(q, 'face', f, 'part', 'bride' if f < nb else 'groom', 'lab', L[f], 'at', V[F[f]].mean(0).round(3).tolist())
