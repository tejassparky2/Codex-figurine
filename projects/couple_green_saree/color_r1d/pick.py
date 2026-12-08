"""pick.py part.npz X Y Z half yaw elev W px,py [px,py ...] -> working-frame centroid + label of the face under each pixel"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, r1d, rv
a = sys.argv
who = "bride" if "bride" in a[1] else "groom"
z = r1d.load(a[1], who); V = z["V"]; F = z["f"]
lk = rv.Look(V, F, z["l"])
ids, cam = lk.ids([float(a[2]), float(a[3]), float(a[4])], float(a[5]), float(a[6]), float(a[7]), int(a[8]))
ids = np.asarray(ids)
for t in a[9:]:
    px, py = (int(v) for v in t.split(","))
    f = int(ids[py, px]) if ids.ndim == 2 else int(ids[py, px, 0])
    if f < 0 or f >= len(F):
        print(t, "none"); continue
    print(t, f, V[F[f]].mean(0).round(2).tolist(), int(z["l"][f]))
