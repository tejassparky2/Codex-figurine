"""quick looks at work/base.npz: grey sculpt + texture, full and face (internal)."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0])
import numpy as np, job, rv
from PIL import Image
z = job.load("base.npz"); V, F, rgb = z["v"], z["f"], z["rgb"]
lk = rv.Look(V, F, np.zeros(len(F)))
h = job.head()
tiles = []
for y in (0, -12, 45, -60, 90, 180):
    im, _ = lk.shot([0, 0, 65], 68, y, 0, 420, mode="grey"); tiles.append(rv.label(im, f"grey y{y}"))
    im, _ = rv.tex_shot(lk, rgb, [0, 0, 65], 68, y, 0, 420); tiles.append(rv.label(im, f"tex y{y}"))
rv.grid(tiles, 4).save(job.H / "renders/internal_base_full.png")
tiles = []
p = h["origin"] + 2 * h["up"]
for y in (h["yaw"] - 0, h["yaw"] + 35, h["yaw"] - 35):
    im, _ = lk.shot(p, 22, y, 0, 600, mode="grey"); tiles.append(rv.label(im, f"grey y{y:.0f}"))
    im, _ = rv.tex_shot(lk, rgb, p, 22, y, 0, 600); tiles.append(rv.label(im, f"tex y{y:.0f}"))
rv.grid(tiles, 2).save(job.H / "renders/internal_base_face.png")
