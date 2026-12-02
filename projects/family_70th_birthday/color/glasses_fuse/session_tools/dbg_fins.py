import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
H = Path(r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
sys.path.insert(0, str(H))
import raycam
name = sys.argv[1]; out = sys.argv[2]
src = H.parent / "parts_preselfsupport" / f"{name}.npz"
if not src.exists(): src = H.parent / "parts" / f"{name}.npz"
z = np.load(src); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
s = np.load(H / f"selfsupport_{name}.npz")
c = V[F].mean(1)
sel = c[:, 2] > V[:, 2].max() - 45
used, inv = np.unique(F[sel], return_inverse=True)
hv, hf, hl = V[used], inv.reshape(-1, 3), L[sel]
fv, ff = s["v"].astype(float), s["f"].astype(np.int64)
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA", "#22CC44"]
VA = np.vstack([hv, fv]); FA = np.vstack([hf, ff + len(hv)]); LA = np.r_[hl, np.full(len(ff), 10)]
bad = s["seeds"][~s["ok"]]
hc = hv[hf].mean(1)
hi = np.zeros(len(FA), bool)
if len(bad):
    d_, _ = cKDTree(bad).query(hc); hi[:len(hf)] = d_ < 0.15
sc = raycam.scene_of(VA, FA)
fz = np.load(H / f"fill_{name}.npz"); fwd = fz["fwd"].astype(float)
cen = s["seeds"].mean(0)
def rot(v, ax, a):
    ax = ax / np.linalg.norm(ax); return v*np.cos(a)+np.cross(ax,v)*np.sin(a)+ax*(ax@v)*(1-np.cos(a))
d = -fwd
views = [("front", d), ("3/4 L", rot(d, np.array([0,0,1.]), np.radians(-40))), ("3/4 R", rot(d, np.array([0,0,1.]), np.radians(40))),
         ("from below-front", rot(d, np.cross(d,[0,0,1.]), np.radians(-45))), ("side L", rot(d, np.array([0,0,1.]), np.radians(-90))), ("side R", rot(d, np.array([0,0,1.]), np.radians(90)))]
tiles = []
for nm, v in views:
    img, _, _ = raycam.render(VA, FA, LA, HEX, v, cen, 24, 16, px=0.05, scene=sc, highlight=hi)
    im = Image.fromarray(img); ImageDraw.Draw(im).text((8, 6), nm, fill=(0, 0, 0)); tiles.append(im)
w, h = tiles[0].size
sheet = Image.new("RGB", (w * 3, h * 2), "white")
for i, t in enumerate(tiles): sheet.paste(t, ((i % 3) * w, (i // 3) * h))
sheet.save(out, quality=88); print("wrote", out, sheet.size)
