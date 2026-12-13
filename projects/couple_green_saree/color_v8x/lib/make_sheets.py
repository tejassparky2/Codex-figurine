"""comparison sheets per head: art (warped onto the front render) | every method, flat filament colours, 40 px/mm,
20 x 20 mm face crop (hairline .. nose), one sheet per view (front, head yaw +60, head yaw -60).
usage: make_sheets.py METHOD ...   -> color_v8x/sheets/<who>_<view>.png (+ _small.jpg)"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

methods = sys.argv[1:]
T = C.X / "scores/tiles"
OUT = C.X / "sheets"; OUT.mkdir(exist_ok=True)
box = (200, 120, 1000, 920)          # 1200 px tile = 30 mm at 40 px/mm -> 20 x 20 mm
for who in ("groom", "bride"):
    for view in ("front", "p60", "m60"):
        tiles = []
        if view == "front":
            a = Image.open(C.X / f"base/art_warp_{who}.png").convert("RGB")
            a = a.resize((1200, 1200), Image.LANCZOS)      # 44 -> 40 px/mm, same camera
            tiles.append(("art (warped)", a.crop(box)))
        for m in methods:
            p = T / f"{m}_{who}_{view}.png"
            if p.exists():
                tiles.append((m, Image.open(p).convert("RGB").crop(box)))
        n = 4; w = 800; rows = (len(tiles) + n - 1) // n
        S = Image.new("RGB", (n * w, rows * w), "white"); dr = ImageDraw.Draw(S)
        for i, (lbl, im) in enumerate(tiles):
            x, y = (i % n) * w, (i // n) * w
            S.paste(im, (x, y)); dr.rectangle((x, y, x + 12 + 9 * len(lbl), y + 22), fill="white")
            dr.text((x + 6, y + 6), lbl, fill=(200, 0, 0))
        S.save(OUT / f"{who}_{view}.png")
        S.resize((S.width // 4, S.height // 4), Image.LANCZOS).save(OUT / f"{who}_{view}_small.jpg", quality=90)
        print(OUT / f"{who}_{view}.png", len(tiles))
