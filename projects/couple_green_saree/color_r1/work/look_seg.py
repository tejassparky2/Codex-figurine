import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
z = np.load("projects/couple_green_saree/scan_r1/rough.npz"); V = z["v"]; F = z["f"]
P = np.load(sys.argv[1]); out = sys.argv[2]
p = tuple(float(x) for x in sys.argv[3].split(",")); half = float(sys.argv[4])
Lp = np.where(P == 1, 8, 7)
lk = rv.Look(V, F, Lp)
tiles = []
for y in (0, -35, 35, -70, 70, 180):
    tiles.append(rv.label(lk.shot(p, half, y, 0, 360, mode="lit")[0], f"y{y}"))
for y in (0, -35, 35, -70, 70, 180):
    tiles.append(rv.label(lk.shot(p, half, y, 0, 360, mode="grey")[0], f"grey y{y}"))
rv.grid(tiles, 6).save(out)
