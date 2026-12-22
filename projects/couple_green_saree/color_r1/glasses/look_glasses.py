"""his glasses before | after, lit labels: level art front (yaw 0), his face-on (yaw -16.4), from below 15 / 35 deg,
from above 20 deg, both 3/4 views (yaw -50 / +40), side (yaw +-80).  Part npz (soled frame, z - 1).
usage: look_glasses.py before.npz after.npz out.png [half]"""
import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import json, numpy as np, rv
C = "projects/couple_green_saree/color_r1/"
fr = json.load(open(C + "work/frames.json"))["groom"]
p = np.asarray(fr["origin"], float) + np.array([0, 0, -1.0]) + np.asarray(fr["up"]) * -0.3
half = float(sys.argv[4]) if len(sys.argv) > 4 else 11
views = [(0, 0, "art front"), (-16.4, 0, "his face-on"), (0, -15, "below 15"), (0, -35, "below 35"), (0, 20, "above 20"),
         (-50, 0, "3/4 his right"), (40, 0, "3/4 his left"), (-85, 0, "side"), (75, 0, "side")]
tiles = []
for path in sys.argv[1:3]:
    z = np.load(path); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16)
    c = V[F].mean(1); keep = np.linalg.norm(c - p, axis=1) < 30
    lk = rv.Look(V, F[keep], L[keep])
    nm = path.split("/")[-1].replace(".npz", "")
    for yaw, el, t in views:
        tiles.append(rv.label(lk.shot(p, half, yaw, el, 380, mode="lit")[0], f"{nm} {t}"))
rv.grid(tiles, len(views)).save(sys.argv[3]); print(sys.argv[3])
