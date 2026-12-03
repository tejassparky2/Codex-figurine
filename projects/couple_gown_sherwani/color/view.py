"""Quick ortho splat view of a labelled or textured npz, with a mm grid. usage: view.py in.npz out.png [front|back|left|right] [labels.npy]"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
z = np.load(sys.argv[1]); V, F = z["v"], z["f"].astype(np.int64)
side = sys.argv[3] if len(sys.argv) > 3 else "front"
PAL = np.array([[222,164,133],[14,14,16],[255,255,255],[239,193,58],[133,76,131],[140,151,157],[255,0,255]], float)
if len(sys.argv) > 4:
    col = PAL[np.minimum(np.load(sys.argv[4]).astype(int), len(PAL) - 1)]
else:
    col = z["rgb"].astype(float)
c = V[F].mean(1)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
d = {"front": np.array([0, 1, 0]), "back": np.array([0, -1, 0]), "left": np.array([1, 0, 0]), "right": np.array([-1, 0, 0])}[side]
h = np.cross(d, [0, 0, 1.0])            # screen-right axis
import os
px = float(os.environ.get("PX", 6.0))
u = c @ h; w = c[:, 2]; depth = c @ d
if os.environ.get("CROP"):                       # CROP="u0 u1 z0 z1" (screen-right mm, height mm)
    a0, a1, b0, b1 = map(float, os.environ["CROP"].split())
    k = (u > a0) & (u < a1) & (w > b0) & (w < b1)
    F, c, col, n, u, w, depth = F[k], c[k], col[k], n[k], u[k], w[k], depth[k]
x0, z1 = u.min() - 5, w.max() + 5
W, H = int((u.max() - x0 + 5) * px), int((z1 - w.min() + 5) * px)
iu = ((u - x0) * px).astype(int); iz = ((z1 - w) * px).astype(int)
order = np.argsort(-depth)               # far first, near overwrite
img = np.full((H, W, 3), 245, np.uint8)
shade = 0.55 + 0.45 * np.clip(-(n @ d), 0, 1)
cc = (col * shade[:, None]).clip(0, 255).astype(np.uint8)
for du in (0, 1):
    for dz in (0, 1):
        img[np.clip(iz[order] + dz, 0, H - 1), np.clip(iu[order] + du, 0, W - 1)] = cc[order]
im = Image.fromarray(img); dr = ImageDraw.Draw(im)
for g in range(int(np.floor(u.min() / 10) * 10), int(u.max()) + 10, 10):
    X = (g - x0) * px; dr.line([(X, 0), (X, 12)], fill=(255, 0, 0)); dr.text((X + 2, 0), str(g), fill=(255, 0, 0))
for g in range(0, int(w.max()) + 10, 10):
    Y = (z1 - g) * px; dr.line([(0, Y), (12, Y)], fill=(255, 0, 0)); dr.text((14, Y - 6), str(g), fill=(255, 0, 0))
im.save(sys.argv[2]); print(sys.argv[2], im.size, "screen-right =", h)
