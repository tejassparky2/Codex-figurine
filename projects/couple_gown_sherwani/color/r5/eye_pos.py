"""eye_pos.json for eyemap.py: per eye c = sculpt surface point at the iris centre (head-frame front view, r4 frames),
n = head-frame normal; all in the 1/SC scaled space."""
import json, numpy as np
from scipy.spatial import cKDTree
import geo
IRIS = {"groom": [(-6.22, 99.79), (7.87, 99.69)], "bride": [(-8.78, 100.85), (8.74, 99.92)]}
V, F, L, par = geo.load(); per = geo.person_of(par); Vw = V * geo.SC
out = {}
for name in ("bride", "groom"):
    fr = json.load(open(geo.C / "r4" / name / "frame.json")); o = np.array(fr["origin"]); M = np.array(fr["M"])
    p = geo.NAMES.index(name); vm = np.zeros(len(V), bool); vm[F[per == p].ravel()] = True
    idx = np.flatnonzero(vm); q = (Vw[idx] - o) @ M.T + [0, 0, 100.]
    for side, (x, z) in zip(("R", "L"), IRIS[name]):
        near = np.hypot(q[:, 0] - x, q[:, 2] - z) < 0.25
        j = idx[near][np.argmin(q[near, 1])]                       # front-most surface point on that line of sight
        n = -M[1]                                                  # M rows: right, -normal, up
        out[f"{name}_{side}"] = dict(c=(V[j]).tolist(), n=n.tolist())
        print(name, side, np.round(V[j], 2), "world", np.round(Vw[j], 2))
json.dump(out, open("eye_pos.json", "w"), indent=1)
