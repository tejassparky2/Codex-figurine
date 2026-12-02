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
EYES = {'screen right': dict(up=[(4.0, 122.62), (4.3, 122.9), (4.7, 123.14), (5.2, 123.28), (5.7, 123.31), (6.2, 123.24), (6.6, 123.12), (6.95, 122.98)],   # v5: upper lid down so the opening at the iris = 0.77 mm like her right eye (identical iris clip)
                             lo=[(4.0, 122.62), (4.3, 122.48), (4.7, 122.44), (5.2, 122.5), (5.7, 122.62), (6.2, 122.78), (6.6, 122.9), (6.95, 122.98)],
                             iris=(5.3, None)),   # v2 (owner 2026-11-28 "left eye not coloured correctly"): clean almond, white both sides
        'screen left':  dict(up=[(-0.35, 121.15), (-0.1, 121.5), (0.1, 121.7), (0.4, 121.87), (0.8, 121.94), (1.2, 121.9), (1.5, 121.83), (1.65, 121.75)],
                             lo=[(-0.35, 121.15), (-0.1, 121.05), (0.2, 121.05), (0.5, 121.12), (0.8, 121.22), (1.1, 121.36), (1.4, 121.53), (1.65, 121.75)],
                             iris=(0.62, None))}   # v4 (owner: "iris size and shape different"): traced on the SCULPT, lids within the
                                                   # sculpted crease so its opening height ~ matches the left eye (0.78 vs 0.85 mm)
R_MM, LASH_MM = 0.56, 0.12   # semi-realistic rule: r ~ 0.8 x opening height (mean 0.81 -> 0.65), capped so white shows both sides; SAME both eyes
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
    sx = np.clip((xmm - xa) / (xb - xa), 0, 1); th = 0.035 + LASH_MM * np.sin(np.pi * sx) ** 0.6   # tapered: thin at both corners
    lash = inx & (zmm >= zt - 0.03) & (zmm < zt + th)
    region = cv2.dilate((op | lash).astype(np.uint8), k(0.35)).astype(bool) & (ids >= 0)
    cls[region] = 0; cls[op] = 2; cls[iris] = 1; cls[lash] = 1
    print('%-12s opening %.2f mm wide, %.2f mm at the iris; iris r %.2f at (%.2f, %.2f)' % (nm, xb - xa, float(fu(ix) - fl(ix)), R_MM, ix, iz))
# teeth v2: ONE band traced on grid_M.png (texture, 0.1 mm grid); the dark mouth corner right of it stays skin (no black in a mouth)
# teeth v3 (owner 2026-11-28 "fix teeth leak and edges"): bottom edge ON the sculpted lower-lip crease (mouth_sculpt_grid.png:
# z = 116.80 + 0.364 (x - 3.0), +0.02 so the white stays on the teeth); left end at the mouth corner x 3.0 (was 2.5: past the lip)
TX = np.array([3.0, 3.2, 3.5, 4.0, 4.4, 4.8, 5.2, 5.5, 5.8, 6.1])
TU = list(zip(TX, [116.84, 117.22, 117.42, 117.56, 117.66, 117.76, 117.86, 117.92, 117.95, 117.97]))
TL = list(zip(TX, 116.82 + 0.364 * (TX - 3.0)))
fu = PchipInterpolator(*np.array(TU).T); fl = PchipInterpolator(*np.array(TL).T)
inx = (xmm > 3.0) & (xmm < 6.1)
teeth = inx & (zmm < fu(np.clip(xmm, 3.0, 6.1))) & (zmm > fl(np.clip(xmm, 3.0, 6.1)))
mw = win(1.6, 7.6, 116.2, 118.8)
mouth_region = mw & cv2.dilate(teeth.astype(np.uint8), k(0.9)).astype(bool)
cls[mouth_region] = 0; cls[teeth] = 2
print('teeth %.2f mm2' % (teeth.sum() / PPM ** 2))
np.save('her_cls2.npy', cls)
P = np.array([[226, 170, 150], [14, 14, 16], [241, 236, 225]], np.float32)
prev = tex.copy(); m = cls >= 0; prev[m] = 0.25 * prev[m] + 0.75 * P[cls[m]]
Image.fromarray(prev.astype(np.uint8)).save('her_design2.png')
