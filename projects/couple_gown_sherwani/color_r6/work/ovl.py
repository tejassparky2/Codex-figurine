"""overlay the colour boundaries of a part dir on its grey sculpt: ovl.py dir out.jpg X Y Z HALF yaws [elev] [W]"""
import sys; sys.path.insert(0, '.')
import numpy as np, cv2
from look import Look
a = sys.argv; d = a[1]; p = [float(x) for x in a[3:6]]; half = float(a[6]); yaws = [float(x) for x in a[7].split(',')]
elev = float(a[8]) if len(a) > 8 else 0; W = int(a[9]) if len(a) > 9 else 420
zb = np.load(d + '/bride.npz'); zg = np.load(d + '/groom.npz')
V = np.concatenate([zb['v'], zg['v']]); F = np.concatenate([zb['f'], zg['f'] + len(zb['v'])]); L = np.concatenate([zb['l'], zg['l']])
lk = Look(V, F, L); row = []
for y in yaws:
    fl = lk.shot(p, half, y, elev, W, 'flat')[0]; g = lk.shot(p, half, y, elev, W, 'grey')[0].copy()
    q = fl.astype(np.int32); key = q[..., 0] * 65536 + q[..., 1] * 256 + q[..., 2]
    e = (key != np.roll(key, 1, 0)) | (key != np.roll(key, 1, 1))
    g[e] = (0, 0, 255)
    cv2.putText(g, f"y{int(y)}", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 200), 2)
    row.append(g)
cv2.imwrite(a[2], np.concatenate(row, 1))
