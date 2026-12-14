"""PORT q-round B: copy a whole v8 npz into port_r1j/work/bride_<TAG>.npz with the masks q_hair.py reads:
eye = the pg2 protect mask, frame = none, parent = identity, protect = eyes | brow pads (black components < 15 mm2 in
the brow box; the 264 mm2 hair component must stay free: as a barrier it would flood the temples).
usage: q_prep.py IN.npz EYE_prot.npy TAG"""
import sys, json, shutil
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
src, eyef, tag = sys.argv[1:4]
W = "work/"
shutil.copy(src, W + f"bride_{tag}.npz")
z = np.load(src); n = len(z["f"])
eye = np.load(eyef).astype(bool); assert len(eye) == n
np.save(W + f"bride_{tag}_eye.npy", eye); np.save(W + f"bride_{tag}_frame.npy", np.zeros(n, bool))
np.save(W + f"bride_{tag}_parent.npy", np.arange(n))
fr = json.load(open("../work/frames.json"))["bride"]
o = np.array(fr["origin"]); R = np.array(fr["right"]); U = np.array(fr["up"])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; per = z["person"]
c = V[F].mean(1); q = c - o; u, v = q @ R, q @ U
blk = np.flatnonzero((L == 1) & (per == 1) & (np.linalg.norm(q, axis=1) < 14))
M = coo_matrix((np.ones(3 * len(blk)), (np.repeat(np.arange(len(blk)), 3), F[blk].ravel())), shape=(len(blk), len(V))).tocsr()
nc, comp = connected_components(M @ M.T, directed=False)
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
ca = np.bincount(comp, A[blk], nc)
inbox = (np.abs(u[blk]) > 1.0) & (np.abs(u[blk]) < 8.5) & (v[blk] > 0.6) & (v[blk] < 4.2)
brow = np.zeros(n, bool); brow[blk[inbox & (ca[comp] < 15)]] = True
np.save(W + f"bride_{tag}_protect.npy", eye | brow)
print("prep", tag, "eye", int(eye.sum()), "brow", int(brow.sum()), "hair comp mm2", round(float(ca.max()), 2))
