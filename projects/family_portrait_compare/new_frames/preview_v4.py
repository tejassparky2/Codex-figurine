"""Owner picture for glasses v4: per person, the glasses ALONE from the side and from above (v3 next to v4: the depth
and the arm size), then v4 on the face from the front, 3/4 and the side.  Head alone (neighbours removed).
usage: python preview_v4.py out.jpg
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import raycam  # noqa: E402

out = Path(sys.argv[1])
HEX = ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F", "#26262C"]
z = np.load(H / "src.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
cen_all = V[F].mean(1)
try:
    font = ImageFont.truetype("arial.ttf", 22)
except OSError:
    font = ImageFont.load_default()


def rotate(v, axis, ang):
    axis = axis / np.linalg.norm(axis)
    return v * np.cos(ang) + np.cross(axis, v) * np.sin(ang) + axis * (axis @ v) * (1 - np.cos(ang))


def tile(VA, FA, LA, view, c, hw, cap, sc=None):
    img, _, _ = raycam.render(VA, FA, LA, HEX, view, c, hw, hw * 0.62, px=hw / 330, scene=sc)
    im = Image.fromarray(img)
    ImageDraw.Draw(im).text((10, 8), cap, fill=(10, 10, 10), font=font)
    return im


rows = []
for name in ("dad", "mom"):
    q3, q4 = np.load(H / f"new3one_{name}.npz"), np.load(H / f"new4one_{name}.npz")
    d, r, u = q4["d"].astype(float), q4["r"].astype(float), q4["u"].astype(float)
    side, top = rotate(d, u, np.radians(-90)), rotate(d, r, np.radians(80))
    row = []
    for tag, q in (("v3 (broke)", q3), ("v4 strong", q4)):
        GV, GF = q["pair_v"].astype(float), q["pair_f"].astype(np.int64)
        c = GV.mean(0)
        row.append(tile(GV, GF, np.full(len(GF), 4), side, c + d * 4, 21, f"{name} {tag}: side"))
    for tag, q in (("v3 (broke)", q3), ("v4 strong", q4)):
        GV, GF = q["pair_v"].astype(float), q["pair_f"].astype(np.int64)
        c = GV.mean(0)
        row.append(tile(GV, GF, np.full(len(GF), 4), top, c + d * 4, 25, f"{name} {tag}: from above"))
    rows.append(row)
    GV, GF = q4["pair_v"].astype(float), q4["pair_f"].astype(np.int64)
    c = GV.mean(0)
    _dl = cen_all - c                                   # this head only: a box (neighbours stand to the sides)
    sel = (np.abs(_dl @ r) < 30) & (np.abs(_dl @ u) < 38) & (_dl @ d > -25) & (_dl @ d < 60)
    used, inv = np.unique(F[sel], return_inverse=True)
    hv, hf, hl = V[used], inv.reshape(-1, 3), L[sel]
    VA = np.vstack([hv, GV]); FA = np.vstack([hf, GF + len(hv)]); LA = np.r_[hl, np.full(len(GF), 4)]
    sc = raycam.scene_of(VA, FA)
    row = [tile(VA, FA, LA, d, c + d * 6, 22, f"{name} v4 on the face: front", sc),
           tile(VA, FA, LA, rotate(d, u, np.radians(-38)), c + d * 6, 24, f"{name} v4: 3/4", sc),
           tile(VA, FA, LA, rotate(d, u, np.radians(38)), c + d * 6, 24, f"{name} v4: 3/4 other side", sc),
           tile(VA, FA, LA, side, c + d * 6, 22, f"{name} v4: side", sc)]
    rows.append(row)
w, h = rows[0][0].size
sheet = Image.new("RGB", (w * 4, h * len(rows)), "white")
for i, tl in enumerate(rows):
    for j, t in enumerate(tl):
        sheet.paste(t.resize((w, h)), (j * w, i * h))
sheet.save(out, quality=90)
print("wrote", out, sheet.size)
