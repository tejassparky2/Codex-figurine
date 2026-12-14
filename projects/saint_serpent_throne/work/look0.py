import sys, numpy as np
sys.path.insert(0, "tools"); import rv
z = np.load("raw.npz"); V, F, rgb = z["v"], z["f"], z["rgb"]
lk = rv.Look(V, F, np.full(len(F), 6))
lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; half = 103
tiles = []
for y in (0, 90, 180, 270):
    tiles.append(rv.label(rv.tex_shot(lk, rgb, c, half, y, 0, 500, 700)[0], f"tex y{y}"))
for y in (0, 90, 180, 270):
    tiles.append(rv.label(lk.shot(c, half, y, 0, 500, mode="grey", Hh=700)[0], f"grey y{y}"))
rv.grid(tiles, 4).save("look/l0.jpg")
