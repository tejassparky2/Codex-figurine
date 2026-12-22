"""both people, grey + lit (debug).  usage: look_both.py npz p half "yaw/elev,..." out.png [W]"""
import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16)
lk = rv.Look(V, F, L)
p = tuple(float(a) for a in sys.argv[2].split(",")); half = float(sys.argv[3])
W = int(sys.argv[6]) if len(sys.argv) > 6 else 600
tiles = []
for y, e in [tuple(map(float, s.split("/"))) for s in sys.argv[4].split(",")]:
    tiles.append(rv.label(lk.shot(p, half, y, e, W, mode="grey")[0], f"grey y{y:.0f} e{e:.0f}"))
    tiles.append(rv.label(lk.shot(p, half, y, e, W, mode="lit")[0], f"lit y{y:.0f} e{e:.0f}"))
rv.grid(tiles, 4).save(sys.argv[5])
