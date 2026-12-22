import sys, os, numpy as np
sys.path.insert(0, os.getcwd())
import r1d, hmap
from scipy import ndimage as ndi
from PIL import Image
z = r1d.load("work/groom_g0.npz", "groom"); V = z["V"]; F = z["f"].astype(np.int64)
fr = np.load("work/frame_mask.npy")
o, eu, ev, en, D = r1d.frame("groom")
PPM = 40
g = hmap.grid(V, F, ~z["cap"], o, eu, ev, en, ab=(0, 0.5), half=9.0, ppm=PPM)
h = g["h"].copy(); bad = ~np.isfinite(h); h[bad] = np.nanmin(h)
fid = g["fid"]
isfr = (fid >= 0) & fr[np.clip(fid, 0, None)]
out = []
for r in (0.6, 0.9, 1.3):
    k = int(r * PPM); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]; fp = xx * xx + yy * yy <= k * k
    th = h - ndi.grey_opening(h, footprint=fp)
    out.append(np.clip(th / 1.5, 0, 1))
img = np.concatenate(out + [isfr.astype(float)], 1)
Image.fromarray((img * 255).astype(np.uint8)).save("work/dbg_tophat.png")
