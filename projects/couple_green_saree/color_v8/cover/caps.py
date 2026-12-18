"""List the glue-cap pieces of the saree bride part (with the groom's two hands) and the groom part."""
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
R = "projects/couple_green_saree/color_v8/ready/"
def comps(V, F, idx):
    sub = F[idx]; m = sparse.coo_matrix((np.ones(sub.size), (np.repeat(np.arange(len(idx)), 3), sub.ravel())), shape=(len(idx), len(V))).tocsr()
    return connected_components(m @ m.T, directed=False)[1]
for nm, p in (("bride", "final/bride_face3e.npz"), ("groom", "glasses/g_D.npz")):
    z = np.load(R + p); V = z["v"].astype(float); F = z["f"].astype(np.int64); print(nm, list(z.keys()), len(F))
    if "cap" not in z: continue
    cap = z["cap"].astype(bool); idx = np.flatnonzero(cap); lab = comps(V, F, idx)
    for k in np.unique(lab):
        ii = idx[lab == k]; a = V[F[ii]]; ar = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1).sum() / 2
        if ar > 3: print(f"  {nm} cap {k}: {len(ii)} faces {ar:.1f} mm2 centre {a.mean((0,1)).round(2)} box {a.reshape(-1,3).min(0).round(1)} {a.reshape(-1,3).max(0).round(1)}")
