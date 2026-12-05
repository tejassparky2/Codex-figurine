"""before / after rows of one spot.  usage: ba.py BEFORE.npz AFTER.npz out.jpg x,y,z,half yaws [mode=lit] [W=360] [elev=0]"""
import sys
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np, cv2
from look import Look, label
a = sys.argv
p = [float(t) for t in a[4].split(',')]; yaws = [float(t) for t in a[5].split(',')]
mode = a[6] if len(a) > 6 else 'lit'; W = int(a[7]) if len(a) > 7 else 360; elev = float(a[8]) if len(a) > 8 else 0
rows = []
for nm, fn in (('before', a[1]), ('after', a[2])):
    z = np.load(fn); lk = Look(z['v'], z['f'], z['l'])
    rows.append(np.concatenate([label(lk.shot(p[:3], p[3], y, elev, W, mode)[0].copy(), f'{nm} y{int(y)}') for y in yaws], 1))
cv2.imwrite(a[3], np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 92])
