import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
H = Path(r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
sys.path.insert(0, str(H)); import raycam
name, out = sys.argv[1], sys.argv[2]
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA"]
try: font = ImageFont.truetype("arial.ttf", 26)
except OSError: font = ImageFont.load_default()
fz = np.load(H / f"fill_{name}.npz"); d = -fz["fwd"].astype(float); d[2] = 0; d /= np.linalg.norm(d)
def rot(v, a):
    ax = np.array([0, 0, 1.0]); return v*np.cos(a)+np.cross(ax,v)*np.sin(a)+ax*(ax@v)*(1-np.cos(a))
views = [("front", d), ("3/4", rot(d, np.radians(-40))), ("3/4 other", rot(d, np.radians(40))), ("side", rot(d, np.radians(-90))), ("side other", rot(d, np.radians(90))), ("from below", rot(d, 0) * 0.6 + np.array([0, 0, 0.8]))]
rows = []
for tag, src in (("before", H.parent / "parts_prejoin" / f"{name}.npz"), ("after", H.parent / "parts" / f"{name}.npz")):
    z = np.load(src); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
    c = V[F].mean(1); sel = c[:, 2] > V[:, 2].max() - 45
    used, inv = np.unique(F[sel], return_inverse=True); hv, hf, hl = V[used], inv.reshape(-1, 3), L[sel]
    sc = raycam.scene_of(hv, hf)
    cen = np.array([hv[:, 0].mean(), hv[:, 1].mean(), V[:, 2].max() - 30])
    row = []
    for nm, v in views:
        img, _, _ = raycam.render(hv, hf, hl, HEX, v, cen, 26, 18, px=0.04, scene=sc)
        im = Image.fromarray(img); ImageDraw.Draw(im).text((10, 8), f"{tag}: {nm}", fill=(0, 0, 0), font=font); row.append(im)
    rows.append(row)
w, h = rows[0][0].size
sheet = Image.new("RGB", (w * 3, h * 4), "white")
for r_, row in enumerate(rows):
    for i, t in enumerate(row):
        sheet.paste(t, ((i % 3) * w, (r_ + 2 * (i // 3) if False else (i // 3) * 2 + r_) * h))
sheet.save(out, quality=88); print("wrote", out, sheet.size)
