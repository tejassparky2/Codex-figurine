"""r1d: eye close-ups (both eyes, yaw 0 / toward the eye 35) for several meshes.  python dv4.py OUT M1 M2 ..."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, rv
FY = r.h["yaw"]
eyes = [("R", np.array([-12.9, -10.3, 87.0]), 35), ("L", np.array([-0.4, -10.4, 89.9]), -35)]
tiles = []
for nm, p, ys in eyes:
    for y in (0, ys):
        for m in sys.argv[2:]:
            z = np.load(m); lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
            tiles.append(rv.label(lk.shot(p, 4.2, FY + y, 0, 520, mode="lit")[0], f"eye {nm} y{y:+d} {m.split('/')[-1]}"))
rv.grid(tiles, 2 * len(sys.argv[2:])).convert("RGB").save(sys.argv[1], quality=90); print("ok")
