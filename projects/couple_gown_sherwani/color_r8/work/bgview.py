"""flat render with the background in magenta + which part/label each pixel is (to tell paint from see-through gaps).
usage: bgview.py NPZ_DIR out.jpg "X,Y,Z,HALF" [...] [--yaws 20,0] [--W 500]   (both parts together; run from color_r8)"""
import sys
import numpy as np, cv2
sys.path.insert(0, '.')
from look import Look, label
from sheet import both

a = sys.argv
yaws = [float(x) for x in a[a.index('--yaws') + 1].split(',')] if '--yaws' in a else [20, 0]
W = int(a[a.index('--W') + 1]) if '--W' in a else 500
spots = [s for i, s in enumerate(a[3:], 3) if s.count(',') >= 3 and a[i - 1] not in ('--yaws', '--W')]
lk = Look(*both(a[1]))
rows = []
for sp in spots:
    q = [float(x) for x in sp.split(',')]
    r = []
    for y in yaws:
        img, cam = lk.shot(q[:3], q[3], y, q[4] if len(q) > 4 else 0, W, 'lit')
        ids, _ = lk.ids(q[:3], q[3], y, q[4] if len(q) > 4 else 0, W)
        img = img.copy(); img[ids < 0] = (255, 0, 255)
        r.append(label(img, f'y{int(y)}'))
    rows.append(np.concatenate(r, 1))
cv2.imwrite(a[2], np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 90])
print('wrote', a[2])
