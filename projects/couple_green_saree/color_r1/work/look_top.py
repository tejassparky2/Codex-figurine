import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
z = np.load(sys.argv[5] if len(sys.argv) > 5 else "projects/couple_green_saree/color_r1/work/body.npz"); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16); P = z["person"]
keep = P == 1
lk = rv.Look(V, F[keep], L[keep])
p = tuple(float(a) for a in sys.argv[1].split(",")); half = float(sys.argv[2])
tiles = []
for y, e in [tuple(map(float, s.split("/"))) for s in sys.argv[3].split(",")]:
    tiles.append(rv.label(lk.shot(p, half, y, e, 600, mode="grey")[0], f"grey y{y:.0f} e{e:.0f}"))
    tiles.append(rv.label(lk.shot(p, half, y, e, 600, mode="lit")[0], f"lit y{y:.0f} e{e:.0f}"))
rv.grid(tiles, 4).save(sys.argv[4])
