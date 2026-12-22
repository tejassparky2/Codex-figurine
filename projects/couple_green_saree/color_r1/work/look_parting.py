import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv, job
V, F, L0 = job.base(); H = job.heads(); h = H["bride"]
z = np.load("projects/couple_green_saree/color_r1/work/plan_labels.npz")
L = z["l"][:len(F)]
lk = rv.Look(V, F, L)
tiles = []
for elev in (20, 45, 70):
    for mode in ("grey", "flat"):
        tiles.append(rv.label(lk.shot(h["origin"] + 6 * h["up"], 7, h["yaw"], elev, 500, mode=mode)[0], f"{mode} e{elev}"))
o = h["origin"] - 4 * h["up"] + 2 * h["right"]
for y in (0, -35, -60):
    tiles.append(rv.label(lk.shot(o, 4, h["yaw"] + y, 0, 500, mode="grey")[0], f"nose grey y{y}"))
rv.grid(tiles, 3).save("projects/couple_green_saree/color_r1/work/her_top_nose.png")
