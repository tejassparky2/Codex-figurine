"""Close-ups of listed spots: per spot, 2 views (along the mean normal of the faces there, and the nearest standard yaw),
lit filament colours, for each model given.  usage: spots.py out.jpg spots.json model1.npz [model2.npz ...]
spots.json: [[x,y,z,half_mm,"name"], ...]"""
import sys, json, math
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[1]))
import rv
out, sp = sys.argv[1], json.load(open(sys.argv[2]))
H8 = list(rv.HEXPV); H8[3] = "#EFC13A"; H8[0] = "#E6BAA8"
models = [np.load(m) for m in sys.argv[3:]]
looks = [rv.Look(z["v"], z["f"], z["l"], H8) for z in models]
z0 = models[0]; V = z0["v"]; F = z0["f"]; C = V[F].mean(1)
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
tr = cKDTree(C)
tiles = []
for x, y, zz, half, name in sp:
    idx = tr.query_ball_point([x, y, zz], max(half * 0.3, 0.5))
    n = N[idx].sum(0); n /= max(np.linalg.norm(n), 1e-9)
    # camera looks along -n: yaw/elev such that d = -n
    d = -n; el = -math.degrees(math.asin(np.clip(d[2], -1, 1))); yaw = math.degrees(math.atan2(d[0], d[1]))
    el = float(np.clip(el, -60, 60))
    for (yw, e) in ((yaw, el), (round(yaw / 45) * 45, 0)):
        for k, lk in enumerate(looks):
            im = lk.shot([x, y, zz], half, yw, e, 300, mode="lit", ss=2)[0].convert("RGB")
            tiles.append(rv.label(im, f"{name} m{k} y{yw:.0f} e{e:.0f}"))
rv.grid(tiles, 2 * len(looks) if len(looks) > 1 else 4).save(out, quality=88)
print("wrote", out, len(tiles))
