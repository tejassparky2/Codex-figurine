"""2-D design of her eyes and teeth on the front camera (Codex method), from the Tripo texture (her_tex.png).
cls map: -1 = no decision; 0 skin, 1 black, 2 white. Writes her_cls.npy + her_design.png (preview over the texture).
Eyes (semi-realistic rule): opening = texture sclera + iris, closed and smoothed into one clean shape -> white;
round black iris fitted to the dark blob (centroid, radius from its height) clipped by the opening; upper lash line
0.13 mm along the opening's top edge; no catchlight. Teeth: the light, low-saturation pixels inside the mouth, smoothed
-> white; lips stay skin (owner rule); nothing black in the mouth."""
import numpy as np, cv2
from PIL import Image
X0, Z1, PPM = -2.0, 128.0, 80
tex = np.asarray(Image.open('her_tex.png').convert('RGB')).astype(np.float32)
ids = np.load('her_ids.npy'); H, W = ids.shape
lab = cv2.cvtColor(tex.astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32); Lc, ac, bc = lab[..., 0] * 100 / 255, lab[..., 1] - 128, lab[..., 2] - 128
chroma = np.hypot(ac, bc)
def px(x, z): return int(round((x - X0) * PPM)), int(round((Z1 - z) * PPM))
def win(x0, x1, z0, z1):
    m = np.zeros((H, W), bool); c0, r1 = px(x0, z0); c1, r0 = px(x1, z1); m[max(r0, 0):r1, max(c0, 0):c1] = True; return m & (ids >= 0)
cls = np.full((H, W), -1, np.int8)
k = lambda mm: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(mm * PPM) | 1),) * 2)
# Eyes TRACED by hand on eye_grid_R.png / eye_grid_L.png (texture, 0.2 mm grid): upper and lower lid curves meet at
# the corners. Same iris radius both eyes (owner rule), centred where the texture iris is.
EYES = {'screen right': dict(up=[(3.79, 122.47), (4.25, 122.84), (4.67, 123.22), (5.0, 123.36), (5.5, 123.43), (6.0, 123.40), (6.54, 123.30), (7.04, 123.20)],
                             lo=[(3.79, 122.47), (4.25, 122.49), (4.875, 122.57), (5.5, 122.72), (6.0, 122.95), (6.54, 123.09), (7.04, 123.20)],
                             iris=(5.21, None)),
        'screen left':  dict(up=[(-0.10, 121.66), (0.0, 121.83), (0.25, 121.97), (0.67, 122.03), (1.08, 121.95), (1.33, 121.80), (1.42, 121.68)],
                             lo=[(-0.10, 121.66), (0.08, 121.41), (0.375, 121.24), (0.75, 121.26), (1.08, 121.45), (1.33, 121.60), (1.42, 121.68)],
                             iris=(0.55, None))}
R_MM, LASH_MM = 0.48, 0.12
from scipy.interpolate import PchipInterpolator
yy, xx = np.mgrid[0:H, 0:W]; xmm = X0 + (xx + 0.5) / PPM; zmm = Z1 - (yy + 0.5) / PPM
for nm, e in EYES.items():
    up = np.array(e['up']); lo = np.array(e['lo'])
    fu = PchipInterpolator(up[:, 0], up[:, 1]); fl = PchipInterpolator(lo[:, 0], lo[:, 1])
    xa, xb = up[0, 0], up[-1, 0]; inx = (xmm > xa) & (xmm < xb)
    zt = np.where(inx, fu(np.clip(xmm, xa, xb)), -1e9); zb = np.where(inx, fl(np.clip(xmm, xa, xb)), 1e9)
    op = inx & (zmm < zt) & (zmm > zb)
    ix = e['iris'][0]; iz = (float(fu(ix)) + float(fl(ix))) / 2
    iris = op & ((xmm - ix) ** 2 + (zmm - iz) ** 2 < R_MM ** 2)
    lash = inx & (zmm >= zt - 0.04) & (zmm < zt + LASH_MM)
    region = cv2.dilate((op | lash).astype(np.uint8), k(0.35)).astype(bool) & (ids >= 0)
    cls[region] = 0; cls[op] = 2; cls[iris] = 1; cls[lash] = 1
    print('%-12s opening %.2f mm wide, %.2f mm at the iris; iris r %.2f at (%.2f, %.2f)' % (nm, xb - xa, float(fu(ix) - fl(ix)), R_MM, ix, iz))
# teeth
mw = win(1.0, 8.6, 115.6, 119.6)
teeth = mw & (Lc > 60) & (chroma < 30)
teeth = cv2.morphologyEx(teeth.astype(np.uint8), cv2.MORPH_CLOSE, k(0.30)); teeth = cv2.morphologyEx(teeth, cv2.MORPH_OPEN, k(0.12))
n_, cc, st, _ = cv2.connectedComponentsWithStats(teeth); teeth = (cc == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]))
teeth = cv2.GaussianBlur(teeth.astype(np.float32), (0, 0), 0.08 * PPM) > 0.5
mouth_region = mw & cv2.dilate(teeth.astype(np.uint8), k(0.6)).astype(bool)
cls[mouth_region] = 0; cls[teeth] = 2
print('teeth %.2f mm2' % (teeth.sum() / PPM ** 2))
np.save('her_cls.npy', cls)
P = np.array([[226, 170, 150], [14, 14, 16], [241, 236, 225]], np.float32)
prev = tex.copy(); m = cls >= 0; prev[m] = 0.25 * prev[m] + 0.75 * P[cls[m]]
Image.fromarray(prev.astype(np.uint8)).save('her_design.png')
