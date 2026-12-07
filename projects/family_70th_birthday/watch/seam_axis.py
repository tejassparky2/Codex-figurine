import numpy as np
from pathlib import Path
P = Path(__file__).resolve().parents[1] / "color" / "parts"
z = np.load(P / "mom.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); cap = z["cap"].astype(bool); L = z["l"]
W = np.load("wrist.npz"); c = W["c"]
# seam = edges shared by a wrist-cap face and a non-cap face
cf = np.linalg.norm(V[F].mean(1) - c, axis=1) < 9
E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); fid = np.tile(np.arange(len(F)), 3)
key = np.sort(E, 1); o = np.lexsort(key.T[::-1]); k = key[o]; same = np.all(k[1:] == k[:-1], 1)
a, b = fid[o][:-1][same], fid[o][1:][same]
m = (cap[a] != cap[b]) & cf[a] & cf[b]
seam = np.unique(k[:-1][same][m]); S = V[seam]
print("seam verts", len(S), "centre", np.round(S.mean(0), 2))
# forearm: mom non-cap faces 3-12 mm from c, on the body side
fc = V[F].mean(1); dv = fc - c
sel = (~cap) & (np.linalg.norm(dv, axis=1) < 14)
Q = fc[sel]
_, s, vt = np.linalg.svd(Q - Q.mean(0)); ax = vt[0]
print("forearm PCA sing", np.round(s / np.sqrt(len(Q)), 2), "axis", np.round(ax, 3))
print("labels near:", np.unique(L[sel], return_counts=True))
pr = (S - c) @ ax; print("seam extent along forearm axis: %.2f .. %.2f" % (pr.min(), pr.max()))
print("bbox seam", np.round(S.min(0), 2), np.round(S.max(0), 2))
np.save("seam_pts.npy", S)
