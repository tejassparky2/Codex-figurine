"""Show the owner the Tripo texture vs our colour: raw150 per-face rgb (quantised to 32 colours) and figure_a5 labels,
same front camera; full figure + face crop. -> renders/tripo_texture_vs_a5.png, tripo_texture_face.png"""
import sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image
r = np.load("raw150.npz"); rgb = r["rgb"].astype(np.uint8)
q = Image.fromarray(rgb[None, :, :]).quantize(32, method=Image.Quantize.MEDIANCUT)
pal = np.array(q.getpalette()[:96]).reshape(32, 3); idx = np.array(q)[0].astype(np.int16)
hexes = ["#%02X%02X%02X" % tuple(c) for c in pal]
lt = rv.Look(r["v"].astype(float), r["f"].astype(np.int64), idx, hexes=hexes)
fz = np.load("figure_a5.npz"); FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
la = rv.Look(fz["v"].astype(float), fz["f"].astype(np.int64), FL)
V = fz["v"]; lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
out = []
for lk in (lt, la):
    im, _ = lk.shot(c, half, yaw=0, elev=0, W=900, mode="lit", Hh=1700); out.append(im)
W, H = out[0].size; T = Image.new("RGB", (2 * W, H), "white"); T.paste(out[0], (0, 0)); T.paste(out[1], (W, 0))
T.save("renders/tripo_texture_vs_a5.png")
# face crop: head = top part; find face by the eye black in our labels render
hc = c.copy(); hc[2] = hi[2] - (hi[2] - lo[2]) * 0.31; hc[0] += float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
f = []
for lk in (lt, la):
    im, _ = lk.shot(hc, (hi[2] - lo[2]) * 0.11, yaw=0, elev=0, W=1000, mode="lit"); f.append(im)
W, H = f[0].size; T = Image.new("RGB", (2 * W, H), "white"); T.paste(f[0], (0, 0)); T.paste(f[1], (W, 0))
T.save("renders/tripo_texture_face.png"); print("ok")
