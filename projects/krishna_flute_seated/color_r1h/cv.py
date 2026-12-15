"""r1e look helper: chin close-ups (lit) for several meshes at yaw 0/+35/-35.  python cv.py OUT.jpg a.npz b.npz ..."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, rv
out = sys.argv[1]; tiles = []; lks = []
for p in sys.argv[2:]:
    z = np.load(p); lks.append((p.split("/")[-1], rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))))
pc = r.O - r.EV * 10.0
for dy in (0, 35, -35):
    for nm, lk in lks:
        tiles.append(rv.label(lk.shot(pc, 10, r.h["yaw"] + dy, -10, 700, mode="lit", Hh=560)[0], f"{nm} chin yaw{dy:+d}"))
rv.grid(tiles, len(lks)).convert("RGB").save(out, quality=90); print(out)
