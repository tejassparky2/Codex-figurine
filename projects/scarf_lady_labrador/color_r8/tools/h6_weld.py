"""h6_weld.py IN.npz OUT.npz [TOL=1e-4] : r8i, weld clusters of vertices closer than TOL mm that hold a zero-area face (area < 1e-10 mm2),
drop the faces that collapse; the vertex list is kept (indices stable for h3_proof; welded vertices left unreferenced at the same place).
Prints open / non-manifold edges after.  Used on the 2 inherited zero-area faces in her left eye's inner-corner white (all label 2)."""
import sys, numpy as np
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); TOL = float(sys.argv[3]) if len(sys.argv) > 3 else 1e-4
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); bad = np.flatnonzero(A < 1e-10)
from scipy.spatial import cKDTree
vs = np.unique(F[bad].ravel()); t = cKDTree(V); grp = set(vs.tolist())
for v in vs: grp |= set(t.query_ball_point(V[v], TOL))
grp = sorted(grp); keep = grp[0]; rep = np.arange(len(V)); rep[grp] = keep
F2 = rep[F]; good = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 0] != F2[:, 2])
print("welded", grp, "labels of dropped faces", np.unique(z["l"][~good]), "dropped", int((~good).sum()))
for k in list(z):
    if k not in ("v", "f") and len(z[k]) == len(F): z[k] = z[k][good]
z["f"] = F2[good].astype(np.int32)
e = np.sort(np.r_[z["f"][:, [0, 1]], z["f"][:, [1, 2]], z["f"][:, [2, 0]]].astype(np.int64), 1); _, c = np.unique(e[:, 0] * (len(V) + 1) + e[:, 1], return_counts=True)
print("open edges", int((c == 1).sum()), "non-manifold", int((c > 2).sum()))
Fz = z["f"].astype(np.int64); A2 = 0.5 * np.linalg.norm(np.cross(V[Fz[:, 1]] - V[Fz[:, 0]], V[Fz[:, 2]] - V[Fz[:, 0]]), axis=1); print("zero-area (<1e-10)", int((A2 < 1e-10).sum()), "(<1e-12)", int((A2 < 1e-12).sum()))
np.savez(sys.argv[2], **z)
