"""Owner picture for glasses v5: each pair on its face from the front (as it will look glued on), each pair as it
prints (frame black, snap-off support walls orange), and the plate layout drawn from the real G-code (first layer and
brim in grey, everything above in black).
usage: python preview_v5.py <v5 out dir> <plate gcode> out.jpg
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree
from skimage.draw import line

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import raycam  # noqa: E402

vdir, gcode, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
HEX = ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F", "#26262C", "#F08A24"]
z = np.load(H / "src.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
cen_all = V[F].mean(1)
try:
    font = ImageFont.truetype("arial.ttf", 22)
except OSError:
    font = ImageFont.load_default()


def tile(VA, FA, LA, view, c, hw, cap, sc=None, hh=None):
    img, _, _ = raycam.render(VA, FA, LA, HEX, view, c, hw, hh or hw * 0.62, px=hw / 330, scene=sc)
    im = Image.fromarray(img)
    ImageDraw.Draw(im).text((10, 8), cap, fill=(10, 10, 10), font=font)
    return im


row1, row2 = [], []
for name in ("dad", "mom"):
    q4 = np.load(H / f"new4one_{name}.npz")
    d, r, u = q4["d"].astype(float), q4["r"].astype(float), q4["u"].astype(float)
    GV, GF = q4["pair_v"].astype(float), q4["pair_f"].astype(np.int64)
    c = GV.mean(0)
    _dl = cen_all - c
    sel = (np.abs(_dl @ r) < 30) & (np.abs(_dl @ u) < 38) & (_dl @ d > -25) & (_dl @ d < 60)
    used, inv = np.unique(F[sel], return_inverse=True)
    hv, hf, hl = V[used], inv.reshape(-1, 3), L[sel]
    VA = np.vstack([hv, GV]); FA = np.vstack([hf, GF + len(hv)]); LA = np.r_[hl, np.full(len(GF), 4)]
    row1.append(tile(VA, FA, LA, d, c + d * 6, 22, f"{name}: v5 glued on, front (same frame as v4)"))
    p = np.load(vdir / f"_v5_{name}.npz")
    PV, PF = p["v"], p["f"]
    dist, _ = cKDTree(p["pv"]).query(PV[PF].mean(1))
    lab = np.where(dist < 0.12, 4, 5)
    cc = (PV.min(0) + PV.max(0)) / 2
    row2.append(tile(PV, PF, lab, np.array([0.55, 0.6, -0.58]), cc, 30, f"{name}: as it prints (orange = snap-off support)"))
# plate layout from the G-code
num = re.compile(r"([XYZE])(-?\d*\.?\d+)")
PX = 0.1
first = np.zeros((2560, 2560), bool); rest = np.zeros((2560, 2560), bool)
x = y = 0.0; k = -1; feat = ""
for ln in open(gcode, encoding="utf-8", errors="replace"):
    if ln.startswith("; Z_HEIGHT:"):
        k += 1; continue
    if ln.startswith("; FEATURE:"):
        feat = ln.split(":")[1].strip(); continue
    if not ln.startswith(("G1 ", "G0 ", "G2 ", "G3 ")):
        continue
    dd = dict((a, float(b)) for a, b in num.findall(ln.split(";")[0]))
    nx, ny = dd.get("X", x), dd.get("Y", y)
    if dd.get("E", 0) > 0 and k >= 0 and feat != "Custom" and (nx != x or ny != y):
        rr, cc_ = line(int(x / PX), int(y / PX), int(nx / PX), int(ny / PX))
        ok = (rr >= 0) & (rr < 2560) & (cc_ >= 0) & (cc_ < 2560)
        (first if k == 0 else rest)[rr[ok], cc_[ok]] = True
    x, y = nx, ny
from scipy import ndimage  # noqa: E402
first = ndimage.binary_dilation(first, iterations=2); rest = ndimage.binary_dilation(rest, iterations=2)
img = np.full((2560, 2560, 3), 236, np.uint8)
img[first] = (150, 150, 150); img[rest] = (20, 20, 22)
plate = Image.fromarray(np.transpose(img, (1, 0, 2))[::-1])           # x right, y up (bed front at the bottom)
w, h = row1[0].size
plate = plate.resize((h * 2, h * 2))
dr = ImageDraw.Draw(plate)
dr.rectangle([0, 0, h * 2 - 1, h * 2 - 1], outline=(90, 90, 90), width=3)
dr.text((10, 8), "A1 plate 256 x 256 from above (bed front at the bottom); grey = first layer + brim", fill=(10, 10, 10), font=font)
sheet = Image.new("RGB", (w * 2 + h * 2, h * 2), "white")
for j, t in enumerate(row1):
    sheet.paste(t, (j * w, 0))
for j, t in enumerate(row2):
    sheet.paste(t.resize((w, h)), (j * w, h))
sheet.paste(plate, (w * 2, 0))
sheet.save(out, quality=90)
print("wrote", out, sheet.size)
