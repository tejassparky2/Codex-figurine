"""r1c crown / temple compare: cv.py a.npz b.npz out.jpg -> rows a / b at face yaw 0, +55, -55, +110, -110 round the crown."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
import rv
pc = r.O + r.EV * 13.0
rows = []
for p in sys.argv[1:3]:
    z = np.load(p); lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
    for dy in (0, 55, -55, 110, -110):
        rows.append(rv.label(lk.shot(pc, 15, r.h["yaw"] + dy, 10, 420, mode="lit")[0], f"{p.split('/')[-1]} yaw{dy:+d}"))
rv.grid(rows, 5).convert("RGB").save(sys.argv[3], quality=88)
