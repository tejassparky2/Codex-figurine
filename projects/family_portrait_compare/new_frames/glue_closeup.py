"""Glue-end close-ups for the owner: for each pair, each arm's last 10 mm.
Top row: the inner (glue) face, seen from inside the head, frame in grey so the surface shows.
Bottom row: the same arm end seated on the printed head, from the side (frame drawn grey so it shows on the black hair).
usage: python glue_closeup.py out.jpg
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import raycam  # noqa: E402

out = Path(sys.argv[1])
src = np.load(H / "src.npz")
SV, SF, SL = src["v"].astype(float), src["f"].astype(np.int64), src["l"].astype(np.int64)
HEX = ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F", "#8A8A92"]
rows_top, rows_bot = [], []
for name in ("dad", "mom"):
    q = np.load(H / f"new3one_{name}.npz")
    V, F = q["pair_v"].astype(float), q["pair_f"].astype(np.int64)
    r, u, d, p0 = q["r"], q["u"], q["d"], q["p0"]
    x = (V - p0) @ r
    t = (V - p0) @ d
    for sgn, side in ((-1, "left"), (1, "right")):
        sv = sgn * x > 3.0
        tmax = t[sv].max()
        end = sv & (t > tmax - 10)
        c = V[end].mean(0)
        # inner face: only this side's faces, camera inside the head looking outward
        fk = sv[F].all(1)
        Fi = F[fk]
        img, _, _ = raycam.render(V, Fi, np.full(len(Fi), 4), HEX, sgn * r, c, 7.0, 5.0, px=0.02)
        im = Image.fromarray(img)
        ImageDraw.Draw(im).text((8, 6), f"{name} {side} arm: glue face (inside)", fill=(0, 0, 0))
        rows_top.append(im)
        # seated on the head, from outside
        VA = np.vstack([SV, V])
        FA = np.vstack([SF, F + len(SV)])
        LA = np.concatenate([SL, np.full(len(F), 4)])                 # frame grey here, so it shows on the black hair
        img2, _, _ = raycam.render(VA, FA, LA, HEX, -sgn * r, c, 7.0, 5.0, px=0.02)
        im2 = Image.fromarray(img2)
        ImageDraw.Draw(im2).text((8, 6), f"{name} {side} arm on the hair, outside (frame grey)", fill=(255, 255, 255))
        rows_bot.append(im2)
W, Hh = rows_top[0].size
sheet = Image.new("RGB", (W * 4, Hh * 2), "white")
for i, (a, b) in enumerate(zip(rows_top, rows_bot)):
    sheet.paste(a, (i * W, 0))
    sheet.paste(b, (i * W, Hh))
sheet.save(out, quality=90)
print("wrote", out, sheet.size)
