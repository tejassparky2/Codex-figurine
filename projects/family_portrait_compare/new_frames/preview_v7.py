"""Owner picture for glasses v7: each pair on its face from the front and from the side (v7 beside v5, so the eye
can check that the front is as slim as before), then the touch map and the as-it-prints drawing that touchmap7.py
made from the real G-code.
usage: python preview_v7.py <touch.jpg from touchmap7.py> out.jpg [--src new7one]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import raycam  # noqa: E402

if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0)
touch, out = Path(sys.argv[1]), Path(sys.argv[2])
SRC = sys.argv[sys.argv.index("--src") + 1] if "--src" in sys.argv else "new7one"
HEX = ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F", "#1B1B20", "#F08A24", "#3C4658"]
z = np.load(H / "src.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
cen_all = V[F].mean(1)
try:
    font = ImageFont.truetype("arial.ttf", 22)
except OSError:
    font = ImageFont.load_default()


def tile(VA, FA, LA, view, c, hw, cap):
    img, _, _ = raycam.render(VA, FA, LA, HEX, view, c, hw, hw * 0.62, px=hw / 300)
    im = Image.fromarray(img)
    dr_ = ImageDraw.Draw(im)
    dr_.rectangle([0, 0, im.size[0], 36], fill=(240, 240, 240))
    dr_.text((10, 7), cap, fill=(10, 10, 10), font=font)
    return im


rows = [[], [], []]
for name in ("dad", "mom"):
    for ver, src in (("v7", SRC), ("v5", "new4one")):
        q = np.load(H / f"{src}_{name}.npz")
        d, r, u, p0 = (q[k].astype(float) for k in ("d", "r", "u", "p0"))
        GV, GF = q["pair_v"].astype(float), q["pair_f"].astype(np.int64)
        c = np.load(H / f"new4one_{name}.npz")["pair_v"].astype(float).mean(0)
        _dl = cen_all - c
        sel = (np.abs(_dl @ r) < 30) & (np.abs(_dl @ u) < 38) & (_dl @ d > -25) & (_dl @ d < 60)
        used, inv = np.unique(F[sel], return_inverse=True)
        hv, hf, hl = V[used], inv.reshape(-1, 3), L[sel]
        VA = np.vstack([hv, GV]); FA = np.vstack([hf, GF + len(hv)])
        LA = np.r_[hl, np.full(len(GF), 4)]
        if ver == "v7":
            rows[0].append(tile(VA, FA, LA, d, c + d * 6, 22, f"{name}: v7 glued on, front"))
            side = d * 0.45 + r * (0.85 if name == "dad" else -0.85) - u * 0.2
            rows[1].append(tile(VA, FA, LA, side, c + d * 10, 22, f"{name}: v7 from the side"))
            rows[1].append(tile(VA, FA, LA, r * (1 if name == "dad" else -1), c + d * 10, 22, f"{name}: v7 straight side"))
        else:
            rows[0].append(tile(VA, FA, LA, d, c + d * 6, 22, f"{name}: v5 (same outline), front"))
w = sum(t.size[0] for t in rows[0])
T = Image.open(touch)
sc = w / T.size[0]
T = T.resize((w, int(T.size[1] * sc)), Image.LANCZOS)
h = rows[0][0].size[1]
sheet = Image.new("RGB", (w, 2 * h + T.size[1]), "white")
for j, rw in enumerate(rows[:2]):
    x = 0
    for t in rw:
        sheet.paste(t, (x, j * h))
        x += t.size[0]
sheet.paste(T, (0, 2 * h))
sheet.save(out, quality=88)
print("wrote", out, sheet.size)
