"""texture + grey clay views of work/base.npz: texlook.py out.jpg [cx cy cz half] [yaws...]"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0]); sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job, rv
z = job.load("base.npz"); V, F, rgb = z["v"], z["f"], z["rgb"]
a = sys.argv[1:]
p = [float(x) for x in a[1:4]] if len(a) > 3 else [0, 0, 65]
half = float(a[4]) if len(a) > 4 else 67
yaws = [float(x) for x in a[5:]] if len(a) > 5 else [0, 90, 180, -90]
lk = rv.Look(V, F, np.zeros(len(F), np.int16))
tiles = []
for y in yaws:
    im, _ = rv.tex_shot(lk, rgb, p, half, y, 0, 600); tiles.append(rv.label(im, f"tex y{int(y)}"))
for y in yaws:
    im, _ = lk.shot(p, half, y, 0, 600, mode="grey"); tiles.append(rv.label(im, f"clay y{int(y)}"))
rv.grid(tiles, len(yaws)).convert("RGB").save(a[0], quality=88)
