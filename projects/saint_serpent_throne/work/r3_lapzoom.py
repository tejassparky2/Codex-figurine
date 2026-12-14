"""r3 lap check: the left end of the lap hands (owner circle r2) at 3x, flat labels + grey clay, yaw 0 / +-35 / +-60 / from above.
usage: r3_lapzoom.py NPZ OUT.jpg [cx cy cz] [fov]"""
import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
rv.GREY = 7
z = np.load(sys.argv[1]); k = rv.Look(z["v"], z["f"], z["l"].astype(np.int16), pal.PREVIEW_HEX)
c = [float(x) for x in sys.argv[3:6]] if len(sys.argv) > 5 else [-6, -16, 55]
fov = float(sys.argv[6]) if len(sys.argv) > 6 else 5.0
t = []
for y, el in ((0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (0, 45)):
    t.append(rv.label(k.shot(c, fov, y, el, 400, mode="flat")[0], f"yaw {y} el {el}")); t.append(rv.label(k.shot(c, fov, y, el, 400, mode="grey")[0], "clay"))
rv.grid(t, 4).save(sys.argv[2])
