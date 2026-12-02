"""Plane cuts of a labelled mesh. spec axis:value:u0:u1:w0:w1 ; axis x -> (y,z); y -> (x,z); z -> (x,y) with -y (front) at the bottom."""
import sys
import numpy as np
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
specs = [s.split(":") for s in sys.argv[3:]]
z = np.load(src); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int)
HEX = ["#D08060", "#000000", "#8888FF", "#2060E0", "#909090", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA", "#22CC44"]
tiles = []
S = 24
for ax, val, u0, u1, w0, w1 in specs:
    a = "xyz".index(ax); b, c = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[a]
    val, u0, u1, w0, w1 = map(float, (val, u0, u1, w0, w1))
    box = (V[:, b] > u0 - 1) & (V[:, b] < u1 + 1) & (V[:, c] > w0 - 1) & (V[:, c] < w1 + 1)
    fs = np.flatnonzero(box[F].any(1)); T = V[F[fs]]; s = T[:, :, a] - val
    cr = (s.min(1) < 0) & (s.max(1) >= 0)
    W = int((u1 - u0) * S); Hh = int((w1 - w0) * S)
    im = Image.new("RGB", (W, Hh), (245, 245, 245)); dr = ImageDraw.Draw(im)
    for ww in np.arange(np.ceil(w0), w1, 1.0): dr.line([(0, (w1 - ww) * S), (W, (w1 - ww) * S)], fill=(220, 220, 220))
    for uu in np.arange(np.ceil(u0), u1, 1.0): dr.line([((uu - u0) * S, 0), ((uu - u0) * S, Hh)], fill=(220, 220, 220))
    for k in np.flatnonzero(cr):
        t = T[k]; ss = s[k]; pts = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if (ss[i] < 0) != (ss[j] < 0):
                w = ss[i] / (ss[i] - ss[j]); p = t[i] + w * (t[j] - t[i]); pts.append(((p[b] - u0) * S, (w1 - p[c]) * S))
        if len(pts) == 2: dr.line(pts, fill=HEX[L[fs[k]]], width=3)
    dr.text((5, 5), f"{ax}={val} u {u0}..{u1} w {w0}..{w1} (1 mm grid)", fill=(200, 0, 0)); tiles.append(im)
w = max(t.size[0] for t in tiles); h = sum(t.size[1] for t in tiles) + 6 * len(tiles)
sh = Image.new("RGB", (w, h), "white"); y = 0
for t in tiles: sh.paste(t, (0, y)); y += t.size[1] + 6
sh.save(out); print(out, sh.size)
