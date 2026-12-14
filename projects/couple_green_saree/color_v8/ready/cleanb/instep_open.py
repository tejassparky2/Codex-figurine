"""Open the instep skin (instep2.py selection): faces of SEL whose distance to the gold left around them is < R are
the thin slivers between the shoe rim and the hem; keep only skin within R of the faces farther than R from gold
(erode from gold, dilate back inside SEL); the rest goes back to gold.  usage: instep_open.py base.npz sel.npy in.npz out.npz R"""
import sys
import numpy as np
from scipy.spatial import cKDTree
base, selp, src, dst, R = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])
z = dict(np.load(src)); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].copy(); C = V[F].mean(1)
sel = np.load(selp)
ar = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
near = np.flatnonzero((np.abs(C[:, 0] - 17) < 19) & (C[:, 2] < 14) & (C[:, 1] < 8))
gold = near[L[near] == 3]
dg, _ = cKDTree(C[gold]).query(C[sel])
core = sel[dg > R]
dc, _ = cKDTree(C[core]).query(C[sel]) if len(core) else (np.full(len(sel), 9e9), None)
keep = dc <= R
back = sel[~keep]
print("instep %.2f mm2: core %.2f mm2, kept %.2f mm2, back to gold %.2f mm2" % (ar[sel].sum(), ar[core].sum(), ar[sel[keep]].sum(), ar[back].sum()))
L[back] = 3
z["l"] = L; np.savez(dst, **z); np.save(dst + ".sel.npy", sel[keep])
