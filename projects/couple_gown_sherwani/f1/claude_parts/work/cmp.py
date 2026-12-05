"""cmp.py out.jpg X,Y,Z HALF a.npz [b.npz ...] [--yaws ..] [--elev E]: grey (first) + flat rows."""
import sys, numpy as np, cv2
from look import Look, label
a = sys.argv[1:]; yaws = [0, -35, 35, -60, 60, -90, 90, 180]; elev = 0
if '--yaws' in a: i = a.index('--yaws'); yaws = [float(x) for x in a[i + 1].split(',')]; del a[i:i + 2]
if '--elev' in a: i = a.index('--elev'); elev = float(a[i + 1]); del a[i:i + 2]
out, p, half = a[0], [float(x) for x in a[1].split(',')], float(a[2])
rows = []
for j, path in enumerate(a[3:]):
    z = np.load(path); lk = Look(z['v'], z['f'], z['l'])
    for m in (['grey', 'flat'] if j == 0 else ['flat']):
        rows.append(np.concatenate([label(lk.shot(p, half, y, elev, 240, m)[0], f'{m} {j} y{int(y)}') for y in yaws], 1))
cv2.imwrite(out, np.concatenate(rows, 0))
