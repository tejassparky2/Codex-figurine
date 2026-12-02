import sys
import numpy as np
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
specs = [s.split(":") for s in sys.argv[3:]]   # axis:value:u0:u1:z0:z1
z = np.load(src); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int)
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA", "#22CC44"]
fin = None
if "glasses" in z.files: fin = None
tiles = []
for ax, val, u0, u1, z0, z1 in specs:
    a = {"x": 0, "y": 1}[ax]; b = 1 - a; val, u0, u1, z0, z1 = map(float, (val, u0, u1, z0, z1))
    T = V[F]; s = T[:, :, a] - val
    cross = (s.min(1) < 0) & (s.max(1) > 0) & (T[:, :, b].max(1) > u0) & (T[:, :, b].min(1) < u1) & (T[:, :, 2].max(1) > z0) & (T[:, :, 2].min(1) < z1)
    S = 60; W = int((u1 - u0) * S); Hh = int((z1 - z0) * S)
    im = Image.new("RGB", (W, Hh), (240, 240, 240)); dr = ImageDraw.Draw(im)
    for zz in np.arange(np.ceil(z0), z1, 1.0):
        dr.line([(0, (z1 - zz) * S), (W, (z1 - zz) * S)], fill=(215, 215, 215))
    for uu in np.arange(np.ceil(u0), u1, 1.0):
        dr.line([((uu - u0) * S, 0), ((uu - u0) * S, Hh)], fill=(215, 215, 215))
    for fi in np.flatnonzero(cross):
        t = T[fi]; ss = s[fi]; pts = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if (ss[i] < 0) != (ss[j] < 0):
                w = ss[i] / (ss[i] - ss[j]); p = t[i] + w * (t[j] - t[i]); pts.append(((p[b] - u0) * S, (z1 - p[2]) * S))
        if len(pts) == 2:
            dr.line(pts, fill=HEX[L[fi]] if L[fi] != 1 else "#000000", width=3)
    dr.text((5, 5), f"{ax}={val}  (1 mm grid)", fill=(0, 0, 0)); tiles.append(im)
w = sum(t.size[0] for t in tiles) + 10 * len(tiles); h = max(t.size[1] for t in tiles)
sh = Image.new("RGB", (w, h), "white"); x = 0
for t in tiles: sh.paste(t, (x, 0)); x += t.size[0] + 10
sh.save(out); print(out, sh.size)
