"""mark a face set white on the lit render (debug).  usage: look_mark.py npz mask.npy p half "yaw/elev,..." out.png"""
import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
z = np.load(sys.argv[1]); M = np.load(sys.argv[2])
V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16).copy(); P = z["person"]
L2 = L.copy(); L2[M] = 2
keep = P == 1
lk = rv.Look(V, F[keep], L[keep]); lk2 = rv.Look(V, F[keep], L2[keep])
p = tuple(float(a) for a in sys.argv[3].split(",")); half = float(sys.argv[4])
tiles = []
for y, e in [tuple(map(float, s.split("/"))) for s in sys.argv[5].split(",")]:
    tiles.append(rv.label(lk.shot(p, half, y, e, 600, mode="grey")[0], f"grey y{y:.0f} e{e:.0f}"))
    tiles.append(rv.label(lk2.shot(p, half, y, e, 600, mode="lit")[0], f"marked y{y:.0f} e{e:.0f}"))
rv.grid(tiles, 4).save(sys.argv[6])
