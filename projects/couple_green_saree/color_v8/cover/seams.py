"""Visible seam lines of the saree joint: edges between a bride glue-cap face and an outside bride face, grouped,
with the outside colour. Skin seams = the groom's wrists (his hands print on her part)."""
import numpy as np, collections
from scipy.cluster.hierarchy import fclusterdata
R = "projects/couple_green_saree/color_v8/ready/"
z = np.load(R + "final/bride_face3e.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); cap = z["cap"].astype(bool); l = z["l"].astype(int)
e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(F)), 3)
o = np.lexsort((e[:, 1], e[:, 0])); e, fid = e[o], fid[o]
same = (e[1:] == e[:-1]).all(1); a, b = fid[:-1][same], fid[1:][same]
x = cap[a] != cap[b]; a, b = a[x], b[x]; out = np.where(cap[a], b, a); ed = e[:-1][same][x]
P = V[ed].mean(1); L = l[out]
for lab in np.unique(L):
    m = L == lab; print("outside label", lab, "seam edges", m.sum())
sk = np.flatnonzero(L == 0); s = sk[np.random.default_rng(0).choice(len(sk), min(6000, len(sk)), replace=False)]
c = fclusterdata(P[s], 2.5, "distance")
for j in np.argsort(-np.bincount(c))[:6]:
    w = s[c == j]
    if len(w) > 20: print(" skin seam group", len(w), "centre", P[w].mean(0).round(2), "box", P[w].min(0).round(1), P[w].max(0).round(1))
np.save("projects/couple_green_saree/color_v8/cover/seam_pts.npy", np.c_[P, L])
