import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
z = np.load("projects/couple_green_saree/scan_r1/rough.npz"); V = z["v"]; F = z["f"]; L = rv.ROUGH2JOB[z["l"]]
P = np.load("projects/couple_green_saree/seg_r1/person.npy")
Lp = np.where(P == 1, 8, 7)
lk = rv.Look(V, F, L)
tiles = []
for y in (0, -35, 35, -70):
    for mode in ("flat", "grey"):
        tiles.append(rv.label(lk.shot((-6, -14, 133), 13, y, 0, 420, mode=mode)[0], f"{mode} y{y}"))
    lk.set_labels(Lp); tiles.append(rv.label(lk.shot((-6, -14, 133), 13, y, 0, 420)[0], f"person y{y}")); lk.set_labels(L)
rv.grid(tiles, 3).save("projects/couple_green_saree/color_r1/work/hand_look.png")
