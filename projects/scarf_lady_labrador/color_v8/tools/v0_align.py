"""v0_align.py: turn the v8 intake mesh into the r8 frame (-x,-y) and rigid-ICP it onto final_r8m (body only, z<108 and whole),
report the residual per region. Writes work/v8_aligned.npz (v, f, rgb) + work/align.json."""
import numpy as np, json, sys
from scipy.spatial import cKDTree
J = "C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador"
o = np.load(J + "/color_r8/work/final_r8m.npz"); n = np.load(J + "/intake_v8/mesh.npz")
v = n["v"].astype(np.float64).copy(); v[:, 0] *= -1; v[:, 1] *= -1
src = v[::15]; T = cKDTree(o["v"].astype(np.float64))
R = np.eye(3); t = np.zeros(3)
for it in range(40):
    p = src @ R.T + t
    d, i = T.query(p); keep = d < np.percentile(d, 80)
    a = p[keep]; b = T.data[i[keep]]
    ca, cb = a.mean(0), b.mean(0); H = (a - ca).T @ (b - cb); U, S, Vt = np.linalg.svd(H)
    Ri = Vt.T @ U.T
    if np.linalg.det(Ri) < 0: Vt[-1] *= -1; Ri = Vt.T @ U.T
    R = Ri @ R; t = Ri @ t + cb - Ri @ ca
vv = v @ R.T + t
d, _ = T.query(vv[::10])
print("residual median %.3f p90 %.3f p99 %.3f" % tuple(np.percentile(d, [50, 90, 99])))
for name, m in [("head z>105", vv[::10, 2] > 105), ("body 40-105", (vv[::10, 2] > 40) & (vv[::10, 2] < 105)), ("low z<40", vv[::10, 2] < 40)]:
    print(name, "median %.3f p90 %.3f" % tuple(np.percentile(d[m], [50, 90])))
np.savez(J + "/color_v8/work/v8_aligned.npz", v=vv.astype(np.float32), f=n["f"], rgb=n["rgb"])
json.dump({"R": R.tolist(), "t": t.tolist(), "pre": "x,y negated"}, open(J + "/color_v8/work/align.json", "w"), indent=1)
