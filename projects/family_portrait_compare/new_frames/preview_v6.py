"""Owner picture for glasses v6: each pair on its face from the front and from 3/4 (front piece black, the two glued
arms dark blue-grey so the joint shows), and the plate drawn from the real G-code (brim grey, slicer support orange,
the glasses black) with every piece named.
usage: python preview_v6.py <v6 out dir> <plate gcode> out.jpg
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from skimage.draw import line

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import raycam  # noqa: E402
from export6 import YCUT  # noqa: E402
from gcode_overhang import parse  # noqa: E402

vdir, gcode, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
HEX = ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F", "#1B1B20", "#F08A24", "#3C4658"]
z = np.load(H / "src.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
cen_all = V[F].mean(1)
try:
    font = ImageFont.truetype("arial.ttf", 22)
    small = ImageFont.truetype("arial.ttf", 17)
except OSError:
    font = small = ImageFont.load_default()


def tile(VA, FA, LA, view, c, hw, cap, hh=None):
    img, _, _ = raycam.render(VA, FA, LA, HEX, view, c, hw, hh or hw * 0.62, px=hw / 330)
    im = Image.fromarray(img)
    dr_ = ImageDraw.Draw(im)
    dr_.rectangle([0, 0, im.size[0], 38], fill=(240, 240, 240))
    dr_.text((10, 8), cap, fill=(10, 10, 10), font=font)
    return im


row1, row2 = [], []
for name in ("dad", "mom"):
    q4 = np.load(H / f"new4one_{name}.npz")
    d, r, u, p0 = (q4[k].astype(float) for k in ("d", "r", "u", "p0"))
    GV, GF = q4["pair_v"].astype(float), q4["pair_f"].astype(np.int64)
    c = GV.mean(0)
    _dl = cen_all - c
    sel = (np.abs(_dl @ r) < 30) & (np.abs(_dl @ u) < 38) & (_dl @ d > -25) & (_dl @ d < 60)
    used, inv = np.unique(F[sel], return_inverse=True)
    hv, hf, hl = V[used], inv.reshape(-1, 3), L[sel]
    arm = ((GV[GF].mean(1) - p0) @ d) > YCUT                       # behind the cut = the glued arms
    VA = np.vstack([hv, GV]); FA = np.vstack([hf, GF + len(hv)])
    row1.append(tile(VA, FA, np.r_[hl, np.full(len(GF), 4)], d, c + d * 6, 22,
                     f"{name}: v6 glued on, front (same frame as v4 and v5)"))
    side = d * 0.45 + r * (0.85 if name == "dad" else -0.85) - u * 0.2
    row2.append(tile(VA, FA, np.r_[hl, np.where(arm, 6, 4)], side, c + d * 10, 22,
                     f"{name}: from the side; blue-grey = the glued arm"))
# plate from the G-code
layers = parse(gcode)
seg = np.array([s for _, _, c in layers for part in c for s in part])
lo = np.r_[seg[:, [0, 2]].min(), seg[:, [1, 3]].min()] - 8
hi = np.r_[seg[:, [0, 2]].max(), seg[:, [1, 3]].max()] + 8
PX = 0.05
shape = tuple(((hi - lo) / PX).astype(int) + 1)


def ras(k):
    g = np.zeros(shape, bool)
    for _, _, c in layers:
        for x0, y0, x1, y1 in c[k]:
            rr, cc = line(int((x0 - lo[0]) / PX), int((y0 - lo[1]) / PX), int((x1 - lo[0]) / PX), int((y1 - lo[1]) / PX))
            g[rr, cc] = True
    return ndimage.binary_dilation(g, iterations=4)


img = np.full(shape + (3,), 240, np.uint8)
img[ras(2)] = (170, 170, 170)
img[ras(1)] = (240, 138, 36)
img[ras(0)] = (20, 20, 24)
plate = Image.fromarray(np.transpose(img, (1, 0, 2))[::-1])           # x right, y up (bed front at the bottom)
w, h = row1[0].size
sc = min(w * 2 / plate.size[0], (h * 2) / plate.size[1])
plate = plate.resize((int(plate.size[0] * sc), int(plate.size[1] * sc)), Image.LANCZOS)
dr = ImageDraw.Draw(plate)
rep = json.load(open(next(vdir.glob("export_v6_report_*.json"))))


def to_px(x, y):
    return (x - lo[0]) / PX * sc, plate.size[1] - (y - lo[1]) / PX * sc


ROW = 42.0
nrow = max(1, int(round((hi[1] - lo[1] - 16) / ROW + 0.4)))
rows = [nm for _ in range(max(1, nrow // 2)) for nm in ("dad", "mom")]
y0 = 128.0 - (len(rows) - 1) * ROW / 2
for i, nm in enumerate(rows):
    px, py = to_px(128.0, y0 + i * ROW + 13.5)
    t = f"{nm.upper()}: front, face up on support"
    dr.text((px - dr.textlength(t, font=small) / 2, py - 9), t, fill=(0, 0, 0), font=small)
    for sx, t in ((-37, "arm for the LEFT end"), (37, "arm for the RIGHT end")):
        px, py = to_px(128.0 + sx, y0 + i * ROW - 17.5)
        dr.text((px - dr.textlength(t, font=small) / 2, py - 9), t, fill=(0, 0, 0), font=small)
sheet = Image.new("RGB", (w * 2, h * 2 + plate.size[1] + 40), "white")
for j, t in enumerate(row1):
    sheet.paste(t, (j * w, 0))
for j, t in enumerate(row2):
    sheet.paste(t, (j * w, h))
ds = ImageDraw.Draw(sheet)
ds.text((10, h * 2 + 8), "As it prints, from above (bed front at the bottom): black = glasses, orange = slicer support "
        "(under the back of the fronts), grey = brim.  Left / right = as the pieces lie on the plate.",
        fill=(10, 10, 10), font=small)
sheet.paste(plate, ((w * 2 - plate.size[0]) // 2, h * 2 + 40))
sheet.save(out, quality=90)
print("wrote", out, sheet.size)
