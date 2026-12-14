"""Where the black is GAINED (red) / LOST (blue) over the before flat render, per view (same camera as front_diff.py).
usage: diff_img.py before.npz OUT.png after1.npz [after2.npz ...]   (rows = afters, columns = views)"""
import sys; sys.path.insert(0, "projects/couple_green_saree/color_v8")
import json, numpy as np, rv
from PIL import Image
C = "projects/couple_green_saree/color_v8/"
fr = json.load(open(C + "work/frames.json"))["groom"]
p = np.asarray(fr["origin"], float) + np.array([0, 0, -1.0]) + np.asarray(fr["up"]) * -0.3
half, W = 11.0, 440
def img(path, yaw, el=0):
    z = np.load(path); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16)
    c = V[F].mean(1); keep = np.linalg.norm(c - p, axis=1) < 30
    a = np.asarray(rv.Look(V, F[keep], L[keep]).shot(p, half, yaw, el, W, mode="flat", ss=1)[0].convert("RGB")).astype(int)
    return a, (np.abs(a - np.array([14, 14, 16])).sum(2) < 30)
views = ((0, 0), (-20.2, 0), (0, -25), (-50, 0), (40, 0))
base = [img(sys.argv[1], y, e) for y, e in views]
rows = []
for pth in sys.argv[3:]:
    tiles = []
    for (y, e), (a0, b0) in zip(views, base):
        _, b1 = img(pth, y, e); t = (a0 * 0.6 + 100).astype(np.uint8)
        t[b1 & ~b0] = [230, 0, 0]; t[b0 & ~b1] = [0, 0, 230]; tiles.append(t)
    rows.append(np.concatenate(tiles, 1))
Image.fromarray(np.concatenate(rows, 0)).save(sys.argv[2])
