import numpy as np, cv2
from scipy import ndimage as ndi
m = np.load('work/g7_map.npz'); H, lab, cr = m['H'], m['lab'], m['cr']
ppm = 100
crb = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 30).astype(np.float32), (0, 0), 1.5)
ring = ndi.binary_fill_holes(lab == 3)
cy, cx = np.argwhere(ring).mean(0)
print('label disc centre px', cx, cy, 'area mm2', ring.sum() / ppm**2)
def peaks(r0, r1, cx, cy):
    pts = []
    for a in np.radians(np.arange(0, 360, 2)):
        r = np.arange(r0, r1, 0.5)
        x = cx + r * np.cos(a); y = cy + r * np.sin(a)
        v = ndi.map_coordinates(crb, [y, x], order=1)
        i = np.argmax(v); pts.append((x[i], y[i], v[i]))
    return np.array(pts)
for it in range(2):
    pin = peaks(60, 150, cx, cy)
    e_in = cv2.fitEllipse(pin[:, :2].astype(np.float32))
    cx, cy = e_in[0]
pout = peaks(150, 230, cx, cy)
print('inner', e_in, 'median v', np.median(pin[:, 2]))
# robust: keep points near the fitted ellipse radius
def robust(p, e):
    for _ in range(3):
        (ex, ey), (w, h), ang = e
        r = np.hypot(p[:, 0] - ex, p[:, 1] - ey); med = np.median(r)
        k = np.abs(r - med) < 6
        e = cv2.fitEllipse(p[k, :2].astype(np.float32))
    return e, k
e_in, kin = robust(pin, e_in)
e_out, kout = robust(pout, cv2.fitEllipse(pout[:, :2].astype(np.float32)))
print('inner robust', e_in, kin.mean()); print('outer robust', e_out, kout.mean())
vis = cv2.cvtColor(np.clip(crb * 30, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
cv2.ellipse(vis, e_in, (0, 0, 255), 1); cv2.ellipse(vis, e_out, (0, 255, 0), 1)
for x, y, _ in pout[~kout]: cv2.circle(vis, (int(x), int(y)), 3, (255, 0, 0), 1)
cv2.imwrite('work/g7_rays.jpg', vis)
np.save('work/g7_ellipses.npy', np.array([*e_in[0], *e_in[1], e_in[2], *e_out[0], *e_out[1], e_out[2]]))
