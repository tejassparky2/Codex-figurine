import sys, numpy as np, cv2
from look import Look, label
import r6
rows = []
for path in sys.argv[2:]:
    z = np.load(path); lk = Look(z['v'], z['f'], z['l'])
    for m in (['grey', 'flat'] if path == sys.argv[2] else ['flat']):
        rows.append(np.concatenate([label(lk.shot((-15, -14, 60), 13, y, 0, 240, m)[0], f'{m} y{y}') for y in (0, -35, 35, -60, 60, -90, 90, 180)], 1))
cv2.imwrite(sys.argv[1], np.concatenate(rows, 0))
