"""each owner circle (circles_r8_map.json) drawn on a yaw-20 (hero direction) close-up of an npz folder: lit | flat | grey,
the circle's 3D cloud projected as a hull (red) and its centre (cross).  usage: circview.py NPZ_DIR out_prefix [W]"""
import sys, json
import numpy as np, cv2
sys.path.insert(0, '.')
from look import Look, label
from sheet import both

a = sys.argv; W = int(a[3]) if len(a) > 3 else 420
lk = Look(*both(a[1]))
M = json.load(open('work/circles_r8_map.json'))
for c in M['circles']:
    P = np.array(c['parts_cloud'], float)
    cen = np.median(P, 0) if c['who'] == 'bride' and c['k'] in (1, 4) else np.array(c['parts'], float)
    half = max(2.0, 1.25 * c['radius_mm'])
    tiles = []
    for mode in ('lit', 'flat', 'grey'):
        img, cam = lk.shot(cen.tolist(), half, 20, 0, W, mode)
        img = img.copy()
        q = cam.project(P)[:, :2].astype(np.int32)
        hull = cv2.convexHull(q)
        cv2.polylines(img, [hull], True, (0, 0, 255), 1)
        x, y = cam.project(np.array([c['parts']], float))[0, :2].astype(int)
        cv2.drawMarker(img, (int(x), int(y)), (255, 0, 0), cv2.MARKER_CROSS, 14, 1)
        tiles.append(label(img, f"{c['who']}{c['k']} {mode}"))
    cv2.imwrite(f"{a[2]}_{c['who']}{c['k']}.jpg", np.concatenate(tiles, 1), [cv2.IMWRITE_JPEG_QUALITY, 90])
print('done')
