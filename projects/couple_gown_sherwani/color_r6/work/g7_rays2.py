import numpy as np, cv2
from scipy import ndimage as ndi
m = np.load('work/g7_map.npz'); cr = m['cr']
crb = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 30).astype(np.float32), (0, 0), 1.5)
im8 = np.clip(crb * 30, 0, 255).astype(np.uint8)
cs = cv2.HoughCircles(cv2.GaussianBlur(im8, (0, 0), 2), cv2.HOUGH_GRADIENT, 1, 5, param1=60, param2=20, minRadius=100, maxRadius=220)
print(cs[0][:8] if cs is not None else None)
def peaks(r0, r1, cx, cy):
    pts = []
    for a in np.radians(np.arange(0, 360, 1.5)):
        r = np.arange(r0, r1, 0.5); x = cx + r * np.cos(a); y = cy + r * np.sin(a)
        v = ndi.map_coordinates(crb, [y, x], order=1); i = np.argmax(v); pts.append((x[i], y[i], v[i]))
    return np.array(pts)
def fit(r0, r1, cx, cy):
    for _ in range(4):
        p = peaks(r0, r1, cx, cy)
        r = np.hypot(p[:, 0] - cx, p[:, 1] - cy); med = np.median(r)
        k = (np.abs(r - med) < 5) & (p[:, 2] > 3)
        e = cv2.fitEllipse(p[k, :2].astype(np.float32))
        cx, cy = e[0]
    return e, p, k
cx, cy = 305, 270
e_in, pin, kin = fit(105, 160, cx, cy)
e_out, pout, kout = fit(158, 215, *e_in[0])
print('inner', e_in, kin.mean()); print('outer', e_out, kout.mean())
vis = cv2.cvtColor(im8, cv2.COLOR_GRAY2BGR)
cv2.ellipse(vis, e_in, (0, 0, 255), 1); cv2.ellipse(vis, e_out, (0, 255, 0), 1)
for x, y, _ in pout[~kout]: cv2.circle(vis, (int(x), int(y)), 3, (255, 0, 0), 1)
for x, y, _ in pin[~kin]: cv2.circle(vis, (int(x), int(y)), 3, (255, 0, 255), 1)
cv2.imwrite('work/g7_rays.jpg', vis)
np.save('work/g7_ellipses.npy', np.array([*e_in[0], *e_in[1], e_in[2], *e_out[0], *e_out[1], e_out[2]]))
