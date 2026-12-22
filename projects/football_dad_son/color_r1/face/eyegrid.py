"""dad's eyes on the grey sculpt in his face frame (a = right, b = up, mm from the iris midpoint), shaded height map
with a 0.5 mm grid (labels every 1 mm) -> face/eyegrid_{l,r}.png for measuring corners / lid margins.
usage: eyegrid.py mesh.npz"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, hmap, ffcam
from PIL import Image, ImageDraw
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64)
o, eu, ev, en, D = ffcam.frame("person1")
c = V[F].mean(1); keep = np.linalg.norm(c - o, axis=1) < 25
PPM = 120
for s, ac in (("l", -D / 2), ("r", D / 2)):
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=(ac, 0.0), half=3.5, ppm=PPM)
    h = g["h"]; ok = np.isfinite(h)
    gy, gx = np.gradient(np.where(ok, h, np.nanmin(h[ok])))
    nrm = np.dstack([-gx * PPM, -gy * PPM * -1, np.ones_like(h)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    shade = np.clip(nrm @ np.array([0.3, 0.5, 0.8]) / np.linalg.norm([0.3, 0.5, 0.8]), 0, 1)
    im = Image.fromarray((np.where(ok, 60 + 190 * shade, 255)).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(im); W = g["W"]
    A, B = g["a"], g["b"]
    for k in np.arange(-6, 6.01, 0.5):
        # vertical lines where a == ac + k ; horizontal where b == k (frame is near-ortho: use pixel mapping)
        px = (k + 3.5) * PPM; py = (3.5 - k) * PPM
        col = (255, 0, 0) if abs(k - round(k)) < 1e-6 else (255, 170, 170)
        d.line([(px, 0), (px, W)], fill=col, width=1); d.line([(0, py), (W, py)], fill=col, width=1)
        if abs(k - round(k)) < 1e-6:
            d.text((px + 2, 2), f"a{ac + k:+.1f}", fill=(200, 0, 0)); d.text((2, py + 2), f"b{k:+.0f}", fill=(200, 0, 0))
    im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"eyegrid_{s}.png"))
    np.savez(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"eyegrid_{s}.npz"), a=A, b=B, h=h)
    print(s, "center a", ac, "pixel a range", np.nanmin(A), np.nanmax(A))
