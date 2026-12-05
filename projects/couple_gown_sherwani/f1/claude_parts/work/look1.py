import sys, numpy as np, cv2
from look import Look, label
part, p, half = sys.argv[1], [float(x) for x in sys.argv[2].split(',')], float(sys.argv[3])
z = np.load(part); lk = Look(z['v'], z['f'], z['l'])
yaws = [float(y) for y in sys.argv[5].split(',')] if len(sys.argv) > 5 else [0, -35, 35, -60, 60, -90, 90, 180]
elev = float(sys.argv[6]) if len(sys.argv) > 6 else 0
rows = [np.concatenate([label(lk.shot(p, half, y, elev, 240, m)[0], f'{m} y{int(y)}') for y in yaws], 1) for m in ('grey', 'flat')]
cv2.imwrite(sys.argv[4], np.concatenate(rows, 0))
