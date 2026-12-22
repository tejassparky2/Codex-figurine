import sys, os, json
import numpy as np
from PIL import Image, ImageDraw
z = np.load("work/bride_in.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]
fit = json.load(open("work/bride_g4x.npz.json"))
WR = {"right": [15.0, -31.0, 114.0], "left": [-1.0, -25.5, 112.5]}
C = V[F].mean(1)
tiles = []
for name in WR:
    a = np.array(fit[name]["axis"]); e1 = np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1)
    cp = np.array(fit[name]["axis_point_perp"]); cu = np.array([cp @ e1, cp @ e2]); rg = fit[name]["groove_r"]
    cand = np.array(fit[name]["cand_t"]); dep = np.array(fit[name]["cand_depth"])
    near = np.flatnonzero(np.linalg.norm(C - WR[name], axis=1) < 8)
    W = C[near]; t = W @ a; uu = np.c_[W @ e1, W @ e2] - cu; r = np.linalg.norm(uu, axis=1); th = np.degrees(np.arctan2(uu[:, 1], uu[:, 0]))
    for s0 in range(-180, 180, 30):
        m = (th >= s0) & (th < s0 + 30) & (r > rg - 1.5) & (r < rg + 2) & (t > cand.min() - 1.5) & (t < cand.max() + 1.5) & np.isin(L[near], [0, 3, 4])
        if m.sum() < 200: continue
        Wd, Hd = 700, 160
        im = Image.new("RGB", (Wd, Hd), "white"); d = ImageDraw.Draw(im)
        tl, th_ = cand.min() - 1.5, cand.max() + 1.5
        X = lambda v: int((v - tl) / (th_ - tl) * (Wd - 1)); Y = lambda v: int(Hd - 1 - (v - (rg - 1.5)) / 3.5 * (Hd - 1))
        for g_, dp in zip(cand, dep):
            d.line([(X(g_), 0), (X(g_), Hd)], fill=(255, 0, 0) if dp > 0.12 else (255, 180, 180))
        for k in np.flatnonzero(m):
            lab = L[near][k]; col = {3: (200, 150, 0), 4: (0, 140, 30), 0: (200, 120, 100)}[int(lab)]
            d.point((X(t[k]), Y(r[k])), fill=col)
        d.text((3, 3), f"{name} th {s0}", fill=(0, 0, 0))
        tiles.append(im)
out = Image.new("RGB", (1400, 160 * ((len(tiles) + 1) // 2)), "white")
for i, im in enumerate(tiles): out.paste(im, ((i % 2) * 700, (i // 2) * 160))
out.save("work/g4_sect.png"); print(len(tiles))
