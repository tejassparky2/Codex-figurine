import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv, job
V, F, L0 = job.base()
L = np.load("projects/couple_green_saree/color_r1/work/labels_s1.npy")
rgbL = L0
lk = rv.Look(V, F, L)
tiles = []
for y in (180, 210, 150, 240):
    for mode in ("grey", "flat"):
        tiles.append(rv.label(lk.shot((-15, 10, 120), 50, y, 0, 520, mode=mode)[0], f"{mode} y{y}"))
rv.grid(tiles, 4).save("projects/couple_green_saree/color_r1/work/back_stole.png")
