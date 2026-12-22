import sys, os, numpy as np
sys.path.insert(0, os.getcwd())
import r1d, hmap
from scipy import ndimage as ndi
from PIL import Image
z = r1d.load("work/groom_g2.npz", "groom"); V = z["V"]; F = z["f"].astype(np.int64)
fr = np.load("work/groom_g2_frame.npy")
o, eu, ev, en, D = r1d.frame("groom")
PPM = 100
g = hmap.grid(V, F, ~z["cap"], o, eu, ev, en, ab=(1.5, -1.0), half=1.6, ppm=PPM)
h = g["h"].copy(); h[~np.isfinite(h)] = np.nanmin(h)
k = int(0.9 * PPM); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
# larger context for opening
g2 = hmap.grid(V, F, ~z["cap"], o, eu, ev, en, ab=(1.5, -1.0), half=3.0, ppm=PPM)
h2 = g2["h"].copy(); h2[~np.isfinite(h2)] = np.nanmin(h2)
th = h2 - ndi.grey_opening(h2, footprint=xx * xx + yy * yy <= k * k)
fid = g2["fid"]; isfr = (fid >= 0) & fr[np.clip(fid, 0, None)]
im = np.zeros(th.shape + (3,), np.uint8)
im[..., 0] = np.clip(th / 0.6 * 255, 0, 255).astype(np.uint8)
im[..., 2] = isfr * 255
im[..., 1] = ((th > 0.2) * 120).astype(np.uint8)
Image.fromarray(im).save("work/dbg_corner.png")
print(np.percentile(th, [50, 90, 99]))
