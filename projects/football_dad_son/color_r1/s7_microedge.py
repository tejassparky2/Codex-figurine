"""color_r1: collapse micro edges (< MIN mm) left by the conforming cuts, which the slicer-style weld of print_gate
turns into degenerate triangles (groom r1: 2 triangles on one 36 nm edge at his glasses, after weld_safe and
rebuild_weld_corners both reported 0 - they weld at another tolerance).  Merges the shorter edge's second vertex into
the first, drops the faces that collapse, keeps every per-face array, and asserts every edge is still used twice.
usage: s7_microedge.py in.npz out.npz [MIN=1e-4]"""
import sys
import numpy as np

MIN = float(sys.argv[3]) if len(sys.argv) > 3 else 1e-4
z = dict(np.load(sys.argv[1]))
V = np.asarray(z["v"], float); F = np.asarray(z["f"], np.int64); n = len(F)
e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
ln = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
short = np.unique(np.sort(e[ln < MIN], 1), axis=0)
rep = np.arange(len(V))
for a, b in short:
    ra, rb = rep[a], rep[b]
    while rep[ra] != ra: ra = rep[ra]
    while rep[rb] != rb: rb = rep[rb]
    if ra != rb: rep[rb] = ra
for i in range(len(rep)):
    r = i
    while rep[r] != r: r = rep[r]
    rep[i] = r
F2 = rep[F]
keep = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 2] != F2[:, 0])
F2 = F2[keep]
e2 = np.sort(np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1)
_, cnt = np.unique(e2[:, 0] * len(V) + e2[:, 1], return_counts=True)
assert (cnt == 2).all(), f"{(cnt != 2).sum()} edges not used twice after the collapse"
for k, v in list(z.items()):
    if k != "f" and hasattr(v, "shape") and v.shape[:1] == (n,):
        z[k] = v[keep]
z["f"] = F2.astype(np.asarray(z["f"]).dtype)
np.savez(sys.argv[2], **z)
print(f"{sys.argv[1]}: {len(short)} micro edges < {MIN} mm collapsed, {(~keep).sum()} faces dropped, edges all used twice")
