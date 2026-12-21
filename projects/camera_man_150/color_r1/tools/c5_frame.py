"""c5_frame.py IN OUT: the glasses frame where it is FUSED to the face (nose pads, rim corners on the nose, hinges): the ray-thickness test
(c3) cannot see a tube there.  Grow grey from the c3 frame into neighbouring non-protected skin/black faces that stand proud of the skin round them
(height over the 25th percentile of a 1 mm neighbourhood > RELMIN mm), up to GROW mm from the frame.  Owner r1c: "Trace correctly" (nose pads, inner rims)."""
import sys, numpy as np
from scipy.spatial import cKDTree
RELMIN = 0.22; GROW = 0.9; BOX = (-19.5, 19.5, -32, 2, 112, 127); GREY = 3
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); pr = z["protect"].astype(bool)
C = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
x0, x1, y0, y1, z0, z1 = BOX
idx = np.flatnonzero((C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0) & (C[:, 1] < y1) & (C[:, 2] > z0) & (C[:, 2] < z1))
Cs, ns = C[idx], n[idx]; T = cKDTree(Cs)
# height above the local skin: along the mean normal of a 1.0 mm neighbourhood, minus that neighbourhood's 25th percentile height
nb = T.query_ball_point(Cs, 1.0, workers=-1)
rel = np.zeros(len(Cs))
for i_, j_ in enumerate(nb):
    m_ = ns[j_].mean(0); m_ /= max(np.linalg.norm(m_), 1e-9); h_ = (Cs[j_] - Cs[i_]) @ m_
    rel[i_] = -np.percentile(h_, 25)
curvy = rel > RELMIN
lab = L[idx].copy(); frame = lab == GREY
# hair is grey too: only grow from frame faces below the hairline band (z < 126) and away from the hair (y < -8 or |x| > 14 = arms)
seed = frame & ((Cs[:, 1] < -8) | (np.abs(Cs[:, 0]) > 14))
d0 = cKDTree(Cs[seed]).query(Cs, workers=-1)[0]
cand = curvy & ~pr[idx] & np.isin(lab, [0, 1]) & (d0 < GROW)
# connected growth: repeatedly add candidates within 0.12 mm of the current frame
cur = seed.copy(); added = 0
for it in range(30):
    dd = cKDTree(Cs[cur]).query(Cs[cand & ~cur], workers=-1)[0]
    new = np.flatnonzero(cand & ~cur)[dd < 0.12]
    if not len(new): break
    cur[new] = True; added += len(new)
lab[cur & ~frame] = GREY; L[idx] = lab
print("frame grown by", added, "faces")
z["l"] = L.astype(np.int16); np.savez(sys.argv[2], **z)
