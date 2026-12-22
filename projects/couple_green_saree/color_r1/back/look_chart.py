import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1"); sys.path.insert(0, "projects/couple_green_saree/color_r1/back")
import numpy as np, time
from PIL import Image, ImageDraw
import chart, rv
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); P = z["person"]
t = time.time()
ch = chart.chart(V, F, P == 1)
print("chart", round(time.time() - t, 1), "s", ch["ids"].shape, "axis z140", ch["axis"][np.argmin(abs(ch["z"] - 140))])
np.savez(sys.argv[2] + ".npz", **ch)
ids = ch["ids"]
pal = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in rv.HEXPV[:6]], np.uint8)
img = np.full(ids.shape + (3,), 255, np.uint8)
m = ids >= 0
img[m] = pal[L[ids[m]]]
r = np.load("projects/couple_green_saree/color_r1/work/bride_relief.npy") if len(sys.argv) < 4 else None
if r is not None and len(r) == len(V):
    rf = np.nanmean(r[F[ids[m]]], 1)
    sh = np.clip(0.5 + rf * 3, 0.15, 1.0)
    img2 = np.full(ids.shape + (3,), 255, np.uint8); img2[m] = (np.stack([sh] * 3, 1) * 255).astype(np.uint8)
else:
    img2 = img
out = np.concatenate([img, img2], 0)
im = Image.fromarray(out); d = ImageDraw.Draw(im)
H = ids.shape[0]
for k in range(2):
    for tdeg in range(-180, 181, 30):
        x = int((tdeg + 180) / 0.4); d.line((x, k * H, x, k * H + 8), fill=(255, 0, 0)); d.text((x + 2, k * H + 2), str(tdeg), fill=(255, 0, 0))
    for zz in range(105, 165, 5):
        y = k * H + int((165 - zz) / 0.12); d.line((0, y, 10, y), fill=(255, 0, 0)); d.text((12, y - 5), str(zz), fill=(255, 0, 0))
im.save(sys.argv[2] + ".png")
