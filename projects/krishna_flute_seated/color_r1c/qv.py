"""r1c quick face views: qv.py model.npz out.jpg [half] -> colour at face yaw 0, +35, -35, -60, +60 (+ el 35)."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
import rv
z = np.load(sys.argv[1]); half = float(sys.argv[3]) if len(sys.argv) > 3 else 13
lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
pf = r.O - r.EV * 2.0; FY = r.h["yaw"]; tiles = []
for dy, el in ((0, 0), (35, 0), (-35, 0), (-60, 0), (60, 0), (0, 30)):
    tiles.append(rv.label(lk.shot(pf, half, FY + dy, el, 640, mode="lit")[0], f"yaw{dy:+d} el{el:+d}"))
rv.grid(tiles, 3).convert("RGB").save(sys.argv[2], quality=90)
