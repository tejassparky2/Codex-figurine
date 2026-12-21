"""v1_transfer.py: r8m labels -> v8 aligned mesh by nearest old face centroid (normal-agreeing, 3 candidates). work/t1.npz"""
import numpy as np
from scipy.spatial import cKDTree
J = "C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/"
o = np.load(J + "color_r8/work/final_r8m.npz"); n = np.load(J + "color_v8/work/v8_aligned.npz")
def cn(v, f):
    v = v.astype(np.float64); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    nn = np.cross(b - a, c - a); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12); return (a + b + c) / 3, nn
oc, on = cn(o["v"], o["f"]); nc, nnr = cn(n["v"], n["f"])
T = cKDTree(oc); d, i = T.query(nc, k=8, workers=-1)
dot = np.einsum("ijk,ik->ij", on[i], nnr)
score = d + 3.0 * (dot < 0.3)               # skip faces facing the other way
best = i[np.arange(len(i)), score.argmin(1)]
l = o["l"][best].astype(np.int16)
print("dist median %.3f p95 %.3f" % tuple(np.percentile(d[:, 0], [50, 95])))
print(np.bincount(l, minlength=8))
np.savez(J + "color_v8/work/t1.npz", v=n["v"], f=n["f"], l=l, rgb=n["rgb"])
