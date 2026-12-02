"""Before/after sheets for the fragile-gate trial: rows = views, columns = versions of one part.
usage: python render_trial.py <name> out.jpg tag=part.npz [tag=part.npz ...]"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
H = Path(__file__).resolve().parents[1] / "glasses_fuse"
sys.path.insert(0, str(H)); import raycam
name, out = sys.argv[1], sys.argv[2]
srcs = [a.split("=") for a in sys.argv[3:]]
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA"]
font = ImageFont.truetype("arial.ttf", 20)
fz = np.load(H / f"fill_{name}.npz"); d = -fz["fwd"].astype(float); d[2] = 0; d /= np.linalg.norm(d); p0 = fz["p0"]
def rot(v, a):
    ax = np.array([0, 0, 1.0]); return v*np.cos(a)+np.cross(ax,v)*np.sin(a)+ax*(ax@v)*(1-np.cos(a))
def pitch(v, deg):
    t = np.radians(deg); return v * np.cos(t) + np.array([0, 0, 1.0]) * np.sin(t)
views = [("front, level", d), ("15 deg from below", pitch(d, 15)), ("20 deg from above", pitch(d, -20)),
         ("3/4", rot(d, np.radians(-40))), ("3/4 other", rot(d, np.radians(40)))]
rows = []
for tag, src in srcs:
    z = np.load(src); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
    c = V[F].mean(1); sel = c[:, 2] > V[:, 2].max() - 45
    used, inv = np.unique(F[sel], return_inverse=True); hv, hf, hl = V[used], inv.reshape(-1, 3), L[sel]
    sc = raycam.scene_of(hv, hf)
    row = []
    for nm, v in views:
        img, _, _ = raycam.render(hv, hf, hl, HEX, v, p0 + d * 3, 19, 11, px=0.05, scene=sc)
        im = Image.fromarray(img); ImageDraw.Draw(im).text((8, 6), f"{tag}: {nm}", fill=(200, 0, 0), font=font); row.append(im)
    rows.append(row)
w, h = rows[0][0].size
sheet = Image.new("RGB", (w * len(rows), h * len(views)), "white")
for r_, row in enumerate(rows):
    for i, t in enumerate(row):
        sheet.paste(t, (r_ * w, i * h))
sheet.save(out, quality=88); print("wrote", out, sheet.size)
