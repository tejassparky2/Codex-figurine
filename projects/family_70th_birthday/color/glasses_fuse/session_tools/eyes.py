import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
H = Path(r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
sys.path.insert(0, str(H)); import raycam
out = sys.argv[1]; names = sys.argv[2:]
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA"]
try: font = ImageFont.truetype("arial.ttf", 24)
except OSError: font = ImageFont.load_default()
def rot(v, a):
    ax = np.array([0, 0, 1.0]); return v*np.cos(a)+np.cross(ax,v)*np.sin(a)+ax*(ax@v)*(1-np.cos(a))
rows = []
for name in names:
    fz = np.load(H / f"fill_{name}.npz"); d = -fz["fwd"].astype(float); p0 = fz["p0"].astype(float)
    dh = d.copy(); dh[2] = 0; dh /= np.linalg.norm(dh)
    for tag, src in (("before", H.parent / "parts_prejoin" / f"{name}.npz"), ("after", H.parent / "parts" / f"{name}.npz")):
        z = np.load(src); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
        c = V[F].mean(1); sel = np.linalg.norm(c - p0, axis=1) < 45
        used, inv = np.unique(F[sel], return_inverse=True); hv, hf, hl = V[used], inv.reshape(-1, 3), L[sel]
        sc = raycam.scene_of(hv, hf); cen = p0 + d * 60
        row = []
        for nm, v in (("front", d), ("3/4", rot(dh, np.radians(-35))), ("3/4 other", rot(dh, np.radians(35)))):
            img, _, _ = raycam.render(hv, hf, hl, HEX, v, cen, 21, 9, px=0.025, scene=sc)
            im = Image.fromarray(img); ImageDraw.Draw(im).text((8, 6), f"{name} {tag}: {nm}", fill=(200, 0, 0), font=font); row.append(im)
        rows.append(row)
w, h = rows[0][0].size
sh = Image.new("RGB", (w * 3, h * len(rows)), "white")
for r, row in enumerate(rows):
    for i, t in enumerate(row): sh.paste(t, (i * w, r * h))
sh = sh.resize((sh.width * 2 // 3, sh.height * 2 // 3)); sh.save(out, quality=90); print("wrote", out, sh.size)
