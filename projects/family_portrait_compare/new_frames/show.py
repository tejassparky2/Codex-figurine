"""Fit pictures: the new pair (orange) on the printed model with the joint marks of the old frame in RED (they must
not show from any angle), plus the new pair alone.
usage: python show.py dad|mom [--close]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import raycam  # noqa: E402

name = sys.argv[1]
close = "--close" in sys.argv
z = np.load(H / "src.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64).copy()
n = np.load(H / f"new_{name}.npz")
Vn, Fn = n["v"].astype(float), n["f"].astype(np.int64)
m = np.load(H / f"masks2_{name}.npz")
mp = np.load(H / f"maps_{name}.npz")
r, u, d, p0, PX, HW, HHH = m["r"], m["u"], m["d"], m["p0"], float(m["px"]), float(m["hw"]), float(m["hh"])
# joint-mark faces: first hits of the mark pixels, grown by 0.3 mm over black faces
mark = np.load(H / f"marks_{name}.npy")
ys, xs = np.nonzero(mark)
cen0 = mp["cen"]
org = cen0[None] + ((xs + 0.5) * PX - HW)[:, None] * r + (HHH - (ys + 0.5) * PX)[:, None] * u - d * 60
sc0 = raycam.scene_of(V, F)
res = sc0.run(org.astype(np.float32), np.repeat(d[None], len(org), 0).astype(np.float32), output=1)
hp = org + d * res["tfar"][:, None]
c = V[F].mean(1)
blk = np.flatnonzero(L == 1)
tr = cKDTree(c[blk])
near = tr.query_ball_point(hp, 0.3)
mf = np.unique(np.concatenate([blk[np.asarray(j, int)] for j in near if len(j)] + [res["primID"].astype(np.int64)]))
L[mf] = 5
hexes = ["#E6BAA8", "#0E0E10", "#F1ECE1", "#17254F", "#FF7A1A", "#FF0000"]
VA = np.vstack([V, Vn])
FA = np.vstack([F, Fn + len(V)])
LA = np.r_[L, np.full(len(Fn), 4)]
scA = raycam.scene_of(VA, FA)
scN = raycam.scene_of(Vn, Fn)
if close:
    cen = p0 + d * 3.0 - u * 2.0
    hw, hh, px = 11, 8, 0.025
    views = [("front", d), ("from left 35", d + 0.7 * r), ("from right 35", d - 0.7 * r), ("from left 60", d + 1.7 * r),
             ("from right 60", d - 1.7 * r), ("from below 30", d + 0.58 * u), ("from above 30", d - 0.58 * u),
             ("below-left", d + 0.6 * u + 0.8 * r), ("below-right", d + 0.6 * u - 0.8 * r)]
else:
    cen = p0 + d * 6.0 + u * 1.0
    hw, hh, px = 26, 17, 0.06
    views = [("front", d), ("3/4 left", d + 0.9 * r), ("3/4 right", d - 0.9 * r), ("left side", r), ("right side", -r),
             ("from above", d * 0.6 - u)]
tiles = []
vis = {}
for lab, v in views:
    v = v / np.linalg.norm(v)
    a, prim, _ = raycam.render(VA, FA, LA, hexes, v, cen, hw, hh, px, scA)
    red = (prim >= 0) & (LA[np.maximum(prim, 0)] == 5)
    vis[lab] = red.sum() * px * px
    im = Image.fromarray(a)
    dr = ImageDraw.Draw(im)
    dr.text((8, 6), f"{name}: {lab}   old joint marks visible: {vis[lab]:.2f} mm2", fill=(0, 0, 0))
    t = np.asarray(im)
    if not close:
        b, _, _ = raycam.render(Vn, Fn, np.zeros(len(Fn), int), ["#3A3A3A"], v, cen, hw, hh, px, scN)
        t = np.concatenate([t, b], 0)
    tiles.append(t)
k = 3
rows = [np.concatenate(tiles[i:i + k], 1) for i in range(0, len(tiles), k)]
out = H / (f"fit_{name}_close.png" if close else f"fit_{name}.png")
Image.fromarray(np.concatenate(rows, 0)).save(out)
print(name, "marks visible (mm2 projected):", {k_: round(v_, 2) for k_, v_ in vis.items()})
print("wrote", out)
