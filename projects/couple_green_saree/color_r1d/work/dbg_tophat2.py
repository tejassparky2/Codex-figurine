import sys, os, numpy as np
sys.path.insert(0, os.getcwd())
import r1d, hmap
from scipy import ndimage as ndi
from PIL import Image
z = r1d.load("work/groom_g0.npz", "groom"); V = z["V"]; F = z["f"].astype(np.int64)
fr = np.load("work/frame_mask.npy")
o, eu, ev, en, D = r1d.frame("groom")
PPM = 60
g = hmap.grid(V, F, ~z["cap"], o, eu, ev, en, ab=(0, 0.5), half=10.5, ppm=PPM)
h = g["h"].copy(); h[~np.isfinite(h)] = np.nanmin(h)
fid = g["fid"]; isfr = (fid >= 0) & fr[np.clip(fid, 0, None)]
zone = ndi.binary_dilation(isfr, iterations=int(1.5 * PPM))
out = []
for r in (0.9, 1.4):
    k = int(r * PPM); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    th = h - ndi.grey_opening(h, footprint=xx * xx + yy * yy <= k * k)
    for T in (0.15, 0.22, 0.3):
        im = np.zeros(h.shape + (3,), np.uint8)
        im[(th > T) & zone] = (255, 255, 255); im[isfr] = (60, 90, 230); im[isfr & (th > T)] = (150, 170, 255)
        out.append(im)
row1 = np.concatenate(out[:3], 1); row2 = np.concatenate(out[3:], 1)
Image.fromarray(np.concatenate([row1, row2], 0)).resize((row1.shape[1] // 2, row1.shape[0])).save("work/dbg_tophat2.png")
