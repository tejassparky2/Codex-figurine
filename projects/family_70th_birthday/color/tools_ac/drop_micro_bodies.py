"""Drop disconnected bodies other than the largest from each part (micro shells left by cut slivers / pinch splits).
usage: python drop_micro_bodies.py parts/*.npz"""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
for p in sys.argv[1:]:
    if p.endswith(".bak.npz"):
        continue
    z = dict(np.load(p)); V = z["v"]; F = z["f"].astype(np.int64); nv = len(V); nf = len(F)
    e = np.r_[F[:, [0, 1]], F[:, [1, 2]]]
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)), directed=False)
    fl = lab[F[:, 0]]; cnt = np.bincount(fl)
    if (cnt > 0).sum() < 2:
        continue
    keep = fl == cnt.argmax()
    per = {k: v for k, v in z.items() if k not in ("v", "f") and hasattr(v, "__len__") and len(v) == nf}
    used = np.unique(F[keep]); rm = -np.ones(nv, np.int64); rm[used] = np.arange(len(used))
    z["v"] = V[used]; z["f"] = rm[F[keep]].astype(z["f"].dtype)
    for k, v in per.items(): z[k] = v[keep]
    np.savez(p, **z); print(p, "dropped", int((~keep).sum()), "faces in", int((cnt > 0).sum()) - 1, "small bodies")
