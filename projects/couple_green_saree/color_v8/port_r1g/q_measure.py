"""PORT q-round: measure the bride's sculpted eye openings on the CLAY (coordinator: 4d->port eyes too small).
Height map along the bride head normal (hmap.grid as pg1), shaded clay + crease map with an a/b mm grid, both eyes.
usage: q_measure.py in.npz out.png"""
import sys, os
import numpy as np, cv2
import r1e
import hmap
from scipy import ndimage as ndi
z = r1e.load(sys.argv[1], "bride"); V = z["V"]; F = z["f"].astype(np.int64); cap = z["cap"].astype(bool)
o, eu, ev, en, _ = r1e.frame("bride")
PPM, HALF, AB = 80, 7.6, (0.0, 0.0)
g = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=AB, half=HALF, ppm=PPM)
W = g["W"]; jj, ii = np.meshgrid(np.arange(W), np.arange(W)); ok = g["fid"] >= 0
Aa = np.c_[jj[ok], ii[ok], np.ones(ok.sum())]
ca = np.linalg.lstsq(Aa, g["a"][ok], rcond=None)[0]; cb = np.linalg.lstsq(Aa, g["b"][ok], rcond=None)[0]
A2 = ca[0] * jj + ca[1] * ii + ca[2]; B2 = cb[0] * jj + cb[1] * ii + cb[2]
h = np.where(np.isfinite(g["h"]), g["h"], np.nanmin(g["h"]))
gy, gx = np.gradient(ndi.gaussian_filter(h, 1.0), 1.0 / PPM)
nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2); shade = np.clip(0.35 + 0.65 * (nz * 0.6 + (-gx * 0.5 + gy * 0.6) * nz), 0, 1)
_H = np.asarray(g["h"], float); _sm = cv2.GaussianBlur(np.nan_to_num(_H, nan=float(np.nanmin(_H))), (0, 0), max(0.04 * PPM, 0.6))
cr = cv2.Laplacian(_sm, cv2.CV_64F, ksize=3) * PPM * PPM / 4      # = color_r6 hmap.crease (concavity > 0); cr = np.clip(np.nan_to_num(cr), 0, 10)
np.savez(os.path.splitext(sys.argv[2])[0] + "_maps.npz", A2=A2, B2=B2, h=h, cr=cr, fid=g["fid"])
L = np.load(sys.argv[1])["l"]
def grid_img(img):
    im = cv2.cvtColor((img * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    for v in np.arange(-8, 8.01, 0.5):
        m = np.abs(A2 - v) < 0.5 / PPM * 1.2; im[m] = (0, 0, 255) if abs(v - round(v)) < 1e-6 else (0, 160, 255)
        m = np.abs(B2 - v) < 0.5 / PPM * 1.2; im[m] = (0, 0, 255) if abs(v - round(v)) < 1e-6 else (0, 160, 255)
    return im
sel = (np.abs(B2) < 2.6) & (np.abs(A2) < 7.3)
rows = np.flatnonzero(sel.any(1)); cols = np.flatnonzero(sel.any(0))
crop = lambda x: x[rows.min():rows.max() + 1, cols.min():cols.max() + 1]
a = grid_img(shade); b = grid_img(np.clip(cr / 6, 0, 1))
out = np.concatenate([crop(a), crop(b)], 0)
# orientation: +a must be to the right, +b up
if ca[0] < 0: out = out[:, ::-1]
cv2.imwrite(sys.argv[2], out)
print("ca", ca, "cb", cb, out.shape)
