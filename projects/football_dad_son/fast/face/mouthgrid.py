"""boy's mouth on the grey sculpt in a front frame (a = +x, b = +z, mm from ORIGIN), shaded height map + 0.5 mm grid
-> face/mouthgrid.png.  usage: mouthgrid.py mesh.npz ox oy oz"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, hmap
from PIL import Image, ImageDraw
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64)
o = np.array([float(t) for t in sys.argv[2:5]]); eu = np.array([1.0, 0, 0]); ev = np.array([0, 0, 1.0]); en = np.array([0, -1.0, 0])
c = V[F].mean(1); keep = np.linalg.norm(c - o, axis=1) < 15
PPM = 80; HALF = 6.0
g = hmap.grid(V, F, keep, o, eu, ev, en, ab=(0, 0), half=HALF, ppm=PPM)
h = g["h"]; ok = np.isfinite(h)
gy, gx = np.gradient(np.where(ok, h, np.nanmin(h[ok])))
nrm = np.dstack([-gx * PPM, gy * PPM, np.ones_like(h)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
shade = np.clip(nrm @ np.array([0.3, 0.5, 0.8]) / np.linalg.norm([0.3, 0.5, 0.8]), 0, 1)
im = Image.fromarray((np.where(ok, 60 + 190 * shade, 255)).astype(np.uint8)).convert("RGB")
d = ImageDraw.Draw(im); W = g["W"]
for k in np.arange(-HALF, HALF + 0.01, 0.5):
    px = (k + HALF) * PPM; py = (HALF - k) * PPM
    col = (255, 0, 0) if abs(k - round(k)) < 1e-6 else (255, 170, 170)
    d.line([(px, 0), (px, W)], fill=col, width=1); d.line([(0, py), (W, py)], fill=col, width=1)
    if abs(k - round(k)) < 1e-6:
        d.text((px + 2, 2), f"a{k:+.0f}", fill=(200, 0, 0)); d.text((2, py + 2), f"b{k:+.0f}", fill=(200, 0, 0))
im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mouthgrid.png"))
print("a range", np.nanmin(g["a"]), np.nanmax(g["a"]), "b range", np.nanmin(g["b"]), np.nanmax(g["b"]))
