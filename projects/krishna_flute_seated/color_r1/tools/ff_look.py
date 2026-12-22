"""face-frame looks (internal): ff_look.py mesh.npz labels.npy|- out.png a0 a1 b0 b1 ppm
grey (normal shading) | texture (base rgb via parent chain if given as mesh 'rgb') | labels, in the head frame."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0])
import numpy as np, job, rv, hmap
from PIL import Image
a = sys.argv[1:]
z = np.load(a[0]); V = z["v"].astype(float); F = z["f"].astype(np.int64)
L = None if a[1] == "-" else np.load(a[1])
out = a[2]; a0, a1, b0, b1, ppm = map(float, a[3:8])
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
half = max(a1 - a0, b1 - b0) / 2
g = hmap.grid(V, F, np.ones(len(F), bool), o, eu, ev, en, ab=((a0 + a1) / 2, (b0 + b1) / 2), half=half, ppm=int(ppm))
fid = g["fid"]; ok = fid >= 0
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
Ld = (-0.3 * eu + 0.5 * ev + 1.0 * en); Ld /= np.linalg.norm(Ld)
sh = np.zeros(fid.shape); sh[ok] = np.clip(np.abs(n[fid[ok]] @ Ld), 0, 1)
grey = np.full(fid.shape + (3,), 245, np.uint8); grey[ok] = (40 + 200 * sh[ok, None]).astype(np.uint8)
tiles = [Image.fromarray(grey)]
if "rgb" in z.files:
    t = np.full(fid.shape + (3,), 245, np.uint8); t[ok] = z["rgb"][fid[ok]]; tiles.append(Image.fromarray(t))
if L is not None:
    pal = np.array([[int(x[i:i + 2], 16) for i in (1, 3, 5)] for x in rv.HEXPV], np.uint8)
    t = np.full(fid.shape + (3,), 245, np.uint8); t[ok] = pal[np.clip(L[fid[ok]], 0, len(pal) - 1)]
    t[ok] = (0.75 * t[ok] + 0.25 * grey[ok]).astype(np.uint8); tiles.append(Image.fromarray(t))
W = tiles[0].size[0]
im = Image.new("RGB", (W * len(tiles), W), (255, 255, 255))
for i, t in enumerate(tiles):
    im.paste(t, (i * W, 0))
im.save(out)
print("grid", g["W"], "a", a0, a1, "b", b0, b1)
