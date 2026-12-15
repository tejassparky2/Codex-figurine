"""r1e look helper: strand spots (lit, 60 px/mm) for several meshes.  python sv.py OUT.jpg a.npz b.npz ...
spots: name, centre xyz, yaw, elevation, half (mm)"""
import sys, json, os
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, rv
SPOTS = json.loads(os.environ.get("SPOTS", "null")) or [
    ["L shoulder strand top", [9.0, -4.0, 62.0], 0, 10, 6.0], ["L shoulder strand top yaw-35", [9.0, -4.0, 62.0], -35, 10, 6.0],
    ["R chest green strand", [-9.0, -8.0, 47.0], 0, 10, 6.0], ["R chest green strand yaw+35", [-9.0, -8.0, 47.0], 35, 10, 6.0]]
out = sys.argv[1]; tiles = []; lks = []
for p in sys.argv[2:]:
    z = np.load(p); lks.append((p.replace("\\", "/").split("/")[-1], rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))))
for nm, p, y, el, hf in SPOTS:
    for mn, lk in lks:
        tiles.append(rv.label(lk.shot(np.array(p, float), hf, y, el, int(120 * hf), mode="lit")[0], f"{mn} {nm}"))
rv.grid(tiles, 2 * len(lks)).convert("RGB").save(out, quality=88); print(out)
