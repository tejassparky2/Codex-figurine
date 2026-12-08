"""Close-ups of autocheck spots (model coords of the npz = the exported 3MF frame). grey | lit | flat per spot.
usage: look_leaks.py model.npz out.png "x,y,z,yaw,elev,half" ...
env LOOK_W (tile px, default 360), LOOK_MODES (default grey,lit,flat)"""
import sys, os
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, rv
from PIL import Image
z = np.load(sys.argv[1]); lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
rows = []; W = int(os.environ.get("LOOK_W", 360)); MODES = os.environ.get("LOOK_MODES", "grey,lit,flat").split(",")
for s in sys.argv[3:]:
    x, y, zz, yaw, el, half = map(float, s.split(","))
    p = np.array([x, y, zz])
    rows.append(rv.grid([rv.label(lk.shot(p, half, yaw, el, W, mode=m)[0], f"{m} {x:.0f},{y:.0f},{zz:.0f} y{yaw:.0f} e{el:.0f}")
                         for m in MODES], len(MODES)))
im = Image.new("RGB", (max(r.size[0] for r in rows), sum(r.size[1] for r in rows)), "white"); yy = 0
for r in rows:
    im.paste(r, (0, yy)); yy += r.size[1]
im.save(sys.argv[2]); print(sys.argv[2], im.size)
