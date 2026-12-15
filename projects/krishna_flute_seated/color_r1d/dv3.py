"""r1d: chin views of several meshes side by side.  python dv3.py OUT M1 M2 ..."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, rv
o, U, FY = r.O, r.EV, r.h["yaw"]
tiles = []
ms = sys.argv[2:]
views = [(0, -10, 11.0, 8), (-35, -10, 11.0, 8), (35, -10, 11.0, 8)]
for y, el, dz, hh in views:
    for m in ms:
        z = np.load(m); lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
        tiles.append(rv.label(lk.shot(o - U * dz, hh, FY + y, el, 560, mode="lit")[0], f"{m.split('/')[-1]} y{y:+d}"))
rv.grid(tiles, len(ms)).convert("RGB").save(sys.argv[1], quality=88); print("ok")
