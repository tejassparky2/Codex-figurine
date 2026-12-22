import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16); P = z["person"]
keep = P == 1
lk = rv.Look(V, F[keep], L[keep])
p = [float(a) for a in sys.argv[3].split(",")] if len(sys.argv) > 3 else (16, 6, 128)
half = float(sys.argv[4]) if len(sys.argv) > 4 else 50
tiles = []
for y in (90, 135, 180, 225, 270):
    tiles.append(rv.label(lk.shot(p, half, y, 0, 560, mode="grey")[0], f"grey y{y}"))
    tiles.append(rv.label(lk.shot(p, half, y, 0, 560, mode="lit")[0], f"lit y{y}"))
rv.grid(tiles, 4).save(sys.argv[2])
