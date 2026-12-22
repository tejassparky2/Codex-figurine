import sys; sys.path.insert(0, '.')
import numpy as np, cv2
from look import Look
d = sys.argv[1]; p = np.array([float(x) for x in sys.argv[3:6]]); half = float(sys.argv[6]); yaws = [float(x) for x in sys.argv[7].split(',')]
elev = float(sys.argv[8]) if len(sys.argv) > 8 else 0
zb = np.load(d + '/bride.npz'); zg = np.load(d + '/groom.npz')
V = np.concatenate([zb['v'], zg['v']]); F = np.concatenate([zb['f'], zg['f'] + len(zb['v'])]); L = np.concatenate([zb['l'], zg['l']])
lk = Look(V, F, L); row = []
for y in yaws:
    for mode in ('flat', 'grey'):
        im, cam = lk.shot(p, half, y, elev, 420, mode)[:2]
        q = np.asarray(cam.project(p[None])).reshape(-1); x0, y0 = int(q[0]), int(q[1])
        im = im.copy(); cv2.circle(im, (x0, y0), 6, (0, 0, 255), 1); cv2.circle(im, (x0, y0), 1, (0, 0, 255), -1)
        row.append(im)
cv2.imwrite(sys.argv[2], np.concatenate(row, 1))
