"""close look at the knee/boot view island (-25.24,-5.72,1.66) and the cuff (51.62,-30,95.38), turned-frame npz.
usage: spot3.py in.npz out.png"""
import sys
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, rv
z = np.load(sys.argv[1]); lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
T = []
for nm, p, h, ys in (("knee", (-25.24, -5.72, 1.66), 5.0, (0, 20, 40, 60, 90)), ("cuff", (51.62, -30.0, 95.38), 3.0, (60, 75, 85, 90, 100))):
    for y in ys:
        T.append(rv.label(lk.shot(p, h, y, 0, 320, mode="lit")[0], f"{nm} y{y}"))
rv.grid(T, 5).save(sys.argv[2])
