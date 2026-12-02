"""Zoomed leak audit of the assembled model: flat filament colours, 1.5x supersampled, each view cut into tiles.
usage: python zoom_audit.py whole/final.npz ../renders/zoom   -> zoom_<view>_<row><col>.png"""
import sys
import numpy as np
sys.path.insert(0, "../../../scripts")
import glb_check as g
from PIL import Image, ImageDraw
src, pre = sys.argv[1], sys.argv[2]
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in
                ["DEA485", "141414", "F4F4F2", "7FB2E5", "A0A0A0", "3B2216", "C8202C", "D9A520", "C49A6C", "F08CAA"]], float)
z = np.load(src); V = z["v"]; F = z["f"].astype(np.int64); L = np.asarray(z["l"]).astype(int)
Vf = V[F].reshape(-1, 3); Ff = np.arange(len(Vf)).reshape(-1, 3); Cv = np.repeat(PAL[L], 3, axis=0)
for az, name, cols, rows in [(0, "front", 3, 2), (180, "back", 3, 2), (90, "right", 1, 2), (270, "left", 1, 2)]:
    im = g.render(Vf, Ff, Cv, [az], size=7200)[0].convert("RGB")
    im = im.resize((im.width * 2 // 3, im.height * 2 // 3), Image.LANCZOS)
    gray = np.asarray(im.convert("L")); fg = np.argwhere(gray < 250)
    y0, x0 = fg.min(0); y1, x1 = fg.max(0)
    im = im.crop((max(x0 - 20, 0), max(y0 - 20, 0), x1 + 20, y1 + 20))
    W, H = im.size
    for r in range(rows):
        for c in range(cols):
            t = im.crop((c * W // cols, r * H // rows, (c + 1) * W // cols, (r + 1) * H // rows))
            ImageDraw.Draw(t).text((6, 6), f"{name} r{r} c{c}", fill=(0, 0, 0))
            t.save(f"{pre}_{name}_{r}{c}.png")
    print(name, im.size)
