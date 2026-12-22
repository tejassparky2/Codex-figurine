"""close look at the two remaining gate view islands on a turned-frame npz.  usage: spot2.py in.npz out.png"""
import sys
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, rv
z = np.load(sys.argv[1]); lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
T = []
for nm, p, ys in (("cuff", (51.64, -30.0, 95.33), (0, 45, 75, 90, 110)), ("sock", (-19.14, 56.33, 39.13), (150, 165, 180, 195, 210))):
    for y in ys:
        T.append(rv.label(lk.shot(p, 4.0, y, 0, 320, mode="lit")[0], f"{nm} y{y}"))
rv.grid(T, 5).save(sys.argv[2])
