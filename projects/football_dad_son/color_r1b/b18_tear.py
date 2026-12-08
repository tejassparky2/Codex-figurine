"""b18: boy's torn curl tip under the fringe (autocheck strand 0.55 mm2 at 16.7,-36.5,147.4 after b16): skin pieces
enclosed in the curl tear (< 2 mm2, centroid within 1 mm) -> black, loose black crumbs (< 0.3 mm2) there -> skin.
usage: b18_tear.py in.npz out.npz"""
import sys, json
sys.path.insert(0, "projects/couple_gown_sherwani/color_r7"); sys.path.insert(0, "scripts")
import numpy as np, scipy.sparse as sp, r6
from scipy.sparse.csgraph import connected_components
P = np.array([16.72, -36.52, 147.36]); b = (5, 35, -42, -20, 143, 152)
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
C = V[F].mean(1); _, ar = r6.normals(V, F)
box = (C[:, 0] > b[0]) & (C[:, 0] < b[1]) & (C[:, 1] > b[2]) & (C[:, 1] < b[3]) & (C[:, 2] > b[4]) & (C[:, 2] < b[5])
info = {}
for lab, to, amax in ((0, 1, 2.0), (1, 0, 0.3)):
    ids = np.flatnonzero(box & (L == lab)); fa, fb = r6.adjacency(F[ids])
    n, c = connected_components(sp.coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(ids),) * 2), directed=False)
    A = np.bincount(c, weights=ar[ids], minlength=n); tot = 0.0
    for k in np.flatnonzero(A < amax):
        m = ids[c == k]
        if np.linalg.norm(np.average(C[m], axis=0, weights=ar[m]) - P) < 1.0:
            L[m] = to; tot += A[k]
    info[f"{lab}->{to}_mm2"] = round(float(tot), 3)
print(json.dumps(info)); z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[2], **z)
