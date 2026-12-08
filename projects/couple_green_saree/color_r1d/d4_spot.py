"""body spot sheet in the WORKING frame: d4_spot.py part.npz out.png X Y Z half yaws(,) [elev=0] [modes=grey,flat] [W=500]
(rv: yaw 0 looks along +y = the front; who = bride if 'bride' in the path)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import r1d, rv
a = sys.argv
who = "bride" if "bride" in a[1] else "groom"
z = r1d.load(a[1], who)
p = [float(a[3]), float(a[4]), float(a[5])]; half = float(a[6])
yaws = [float(t) for t in a[7].split(",")]
elevs = [float(t) for t in a[8].split(",")] if len(a) > 8 else [0.0]
modes = a[9].split(",") if len(a) > 9 else ["grey", "flat"]
W = int(a[10]) if len(a) > 10 else 500
lk = rv.Look(z["V"], z["f"], z["l"])
tiles = []
for e in elevs:
    for y in yaws:
        for m in modes:
            im, _ = lk.shot(p, half, y, e, W, mode=m)
            tiles.append(rv.label(im, f"{m} y{y:+.0f} e{e:+.0f}"))
rv.grid(tiles, min(len(tiles), 4)).save(a[2]); print("wrote", a[2])
