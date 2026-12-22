"""r5g_lashclose.py IN OUT [r=0.3] [frac=0.62] : in boxes round both eyes, close the notches of skin between the black lash teeth:
a skin face whose 0.3 mm surroundings are mostly (> frac) black turns black (straight edges sit at ~0.5, so they do not move)."""
import sys, numpy as np
from scipy.spatial import cKDTree
d = dict(np.load(sys.argv[1])); V, F, L = d["v"], d["f"], d["l"].copy()
r = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3; fr = float(sys.argv[4]) if len(sys.argv) > 4 else 0.62
C = V[F].mean(1); A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
cents = [np.array([-36.84, -38.78, 120.86]), np.array([-27.55, -35.46, 124.11])]
box = np.zeros(len(F), bool)
for c in cents: box |= (np.abs(C - c) < [5.5, 4, 3.0]).all(1)
idx = np.where(box)[0]; T = cKDTree(C[idx]); tot = 0
for it in range(3):
    sk = idx[L[idx] == 0]
    nb = T.query_ball_point(C[sk], r, workers=-1)
    flip = []
    for f, n in zip(sk, nb):
        n = idx[n]; a = A[n]; blk = a[L[n] == 1].sum(); s = a.sum()
        if s > 0 and blk / s > fr: flip.append(f)
    flip = np.array(flip, int)
    if len(flip) == 0: break
    L[flip] = 1; tot += A[flip].sum(); print("iter", it, "skin -> black %.3f mm2" % A[flip].sum())
d["l"] = L; np.savez_compressed(sys.argv[2], **d); print("total %.3f mm2" % tot)
