"""A13: every A13 skin face in the eye windows (rr < 8 mm, iris frame) whose nearest A10 face (< 0.03 mm) was black
-> black (hidden walls the face-frame view misses).  Prints the mm2 before/after.  usage: a13_restore3d.py [--fix]"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
a = np.load("figure_a15.npz"); b = dict(np.load("figure_a16b.npz"))
ca = a["v"][a["f"]].mean(1).astype(float); cb = b["v"][b["f"]].mean(1).astype(float); la = a["l"]; lb_ = b["l"].astype(np.int16)
Vb, Fb = b["v"].astype(float), b["f"].astype(np.int64); ar = np.linalg.norm(np.cross(Vb[Fb[:, 1]] - Vb[Fb[:, 0]], Vb[Fb[:, 2]] - Vb[Fb[:, 0]]), axis=1) / 2
res = {}
for nm, e in EJ.items():
    ic = e["iris_c_ab"]
    wa = (np.hypot((ca - o) @ eu - ic[0], (ca - o) @ ev - ic[1]) < 8.0) & ((ca - o) @ en > -6)
    wb = (np.hypot((cb - o) @ eu - ic[0], (cb - o) @ ev - ic[1]) < 8.0) & ((cb - o) @ en > -6)
    ia = np.flatnonzero(wa); t = cKDTree(ca[ia]); qb = np.flatnonzero(wb & (lb_ == 0))
    d, j = t.query(cb[qb]); bad = qb[(d < 0.03) & (la[ia[j]] == 1)]
    res[nm] = dict(A10black_A13skin_mm2=round(float(ar[bad].sum()), 4))
    if "--fix" in sys.argv:
        lb_[bad] = 1
print(res)
if "--fix" in sys.argv:
    b["l"] = lb_; np.savez("figure_a16b.npz", **b)
json.dump(res, open("a16b_vs_a15_3d.json", "w"), indent=1)
