"""category map of the s5b decision: who decided each face (debug).  usage: look_cat.py out.npz dbg.npz p half "yaw/elev,..." out.png"""
import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
z = np.load(sys.argv[1]); d = np.load(sys.argv[2])
V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16); P = z["person"]
cat = np.zeros(len(F), np.int16)           # 0 untouched (show label dimmed)
cat[d["wl"]] = 1                           # in the left window but undecided
cat[d["R"]] = 2
cat[d["RL"]] = 3
keep = P == 1
# palette via label ids: map categories into fake labels using rv hexes: 0 skin,1 black,2 white,3 gold,4 green,5 red
fake = np.where(cat == 0, 2, np.where(cat == 1, 3, np.where(cat == 2, 4, 5)))
lk = rv.Look(V, F[keep], L[keep])
lk2 = rv.Look(V, F[keep], fake[keep])
p = tuple(float(a) for a in sys.argv[3].split(",")); half = float(sys.argv[4])
tiles = []
for y, e in [tuple(map(float, s.split("/"))) for s in sys.argv[5].split(",")]:
    tiles.append(rv.label(lk.shot(p, half, y, e, 600, mode="lit")[0], f"lit y{y:.0f} e{e:.0f}"))
    tiles.append(rv.label(lk2.shot(p, half, y, e, 600, mode="flat")[0], f"cat y{y:.0f}: white none, gold wl only, green R, red RL"))
rv.grid(tiles, 4).save(sys.argv[6])
