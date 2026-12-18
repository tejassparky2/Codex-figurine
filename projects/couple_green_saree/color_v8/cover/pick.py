"""Keep only the strip pieces on the cuff ring (drop the separate seam where the back of his hand meets the chain)."""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
pre, zmax = sys.argv[1], float(sys.argv[2])
for kind in ("world", "print"):
    z = np.load(f"{pre}_{kind}.npz"); v, f = z["v"], z["f"]
    if kind == "world":
        m = coo_matrix((np.ones(f.size), (np.repeat(np.arange(len(f)), 3), f.ravel())), shape=(len(f), len(v))).tocsr()
        _, lab = connected_components(m @ m.T, directed=False); cnt = np.bincount(lab)
        cen = np.array([v[f[lab == k]].reshape(-1, 3).mean(0) for k in range(len(cnt))])
        keep = (cnt >= 2000) & (cen[:, 2] < zmax)
        for k in np.argsort(-cnt)[:8]: print(k, cnt[k], cen[k].round(1), "KEEP" if keep[k] else "")
        sel = keep[lab]
    fs = f[sel]; u, inv = np.unique(fs, return_inverse=True); vv = v[u]
    if kind == "print": vv = vv - [0, 0, vv[:, 2].min()]
    np.savez(f"{pre}_{kind}.npz", v=vv, f=inv.reshape(-1, 3), l=z["l"][sel])
    print(kind, len(fs), "faces", np.ptp(vv, 0).round(2))
