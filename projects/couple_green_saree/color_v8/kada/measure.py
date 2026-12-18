"""Groom front-wrist glue seam (groom part g_D cuff side <-> bride part, which carries his hand). Owner 2026-12-19:
"make gold jewelry for his hand like watch we made rather then dress continue ... front is main". Same method as the
family-70 mom watch (projects/family_70th_birthday/watch). Writes wrist.npz: c, n (forearm -> hand), u, w."""
import numpy as np
from pathlib import Path
from scipy import sparse
from scipy.sparse.csgraph import connected_components
R = Path(__file__).resolve().parents[1] / "ready"
G = np.load(R / "glasses/g_D.npz"); B = np.load(R / "final/bride_face3e.npz")
C0 = np.array([-9.22, -12.01, 130.0])
for nm, z in (("groom", G), ("bride", B)):
    V, F, cap = z["v"].astype(float), z["f"].astype(np.int64), z["cap"].astype(bool)
    idx = np.flatnonzero(cap); sub = F[idx]
    m = sparse.coo_matrix((np.ones(sub.size), (np.repeat(np.arange(len(idx)), 3), sub.ravel())), shape=(len(idx), len(V))).tocsr()
    lab = connected_components(m @ m.T, directed=False)[1]
    for k in np.unique(lab):
        ii = idx[lab == k]; a = V[F[ii]]; cz = a.mean((0, 1)); ar = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1).sum() / 2
        if np.linalg.norm(cz - C0) < 12: print(nm, "cap", k, len(ii), "faces", round(ar, 1), "mm2 centre", cz.round(2))
