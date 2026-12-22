"""f2_dash.py IN OUT SPEC.json [X,Y,Z=-23.6,-32.6,126.6] [R=3.0] : loose black dashes on the temple skin past her left eye's outer corner -> skin.
In a ball of R mm: black opened by 0.15 mm (a face stays when it is within 0.15 mm of a face whose whole 0.15 mm surroundings are black), then
connected pieces < 0.6 mm2 (and everything the opening removed) -> skin.  The lash band (inside its polygon in the eye view) is never touched."""
import sys, json, numpy as np
from matplotlib.path import Path as MP
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, __file__.rsplit("f2_dash.py", 1)[0]); import e0
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].copy(); C = V[F].mean(1)
D = np.array([float(t) for t in (sys.argv[4] if len(sys.argv) > 4 else "-23.6,-32.6,126.6").split(",")]); R = float(sys.argv[5]) if len(sys.argv) > 5 else 3.0
T = V[F]; A = .5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
i = np.flatnonzero(np.linalg.norm(C - D, axis=1) < R + 0.4); t = cKDTree(C[i]); blk = L[i] == 1
nb = t.query_ball_point(C[i], 0.15); core = np.array([blk[j] and blk[n].all() for j, n in enumerate(nb)]); opened = blk & np.array([core[n].any() for n in nb])
o = np.flatnonzero(opened); loc = np.full(len(F), -1); loc[i[o]] = np.arange(len(o)); Fo = F[i[o]]
e = np.sort(np.concatenate([Fo[:, [0, 1]], Fo[:, [1, 2]], Fo[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(o)), 3); key = e[:, 0] * (len(V) + 1) + e[:, 1]; s = np.argsort(key); same = key[s][1:] == key[s][:-1]
nc, lab = connected_components(coo_matrix((np.ones(same.sum()), (fid[s][:-1][same], fid[s][1:][same])), shape=(len(o),) * 2), directed=False); ar = np.bincount(lab, A[i[o]], nc)
big = np.zeros(len(i), bool); big[o[ar[lab] >= 0.6]] = True
E = e0.Eye("r"); xy, zz = E.xyz(C[i]); P = np.asarray(json.load(open(sys.argv[3]))[1]["poly"]); band = MP(P).contains_points(xy, radius=0.05) & (np.abs(zz) < 2.5)
rm = blk & ~big & ~band & (np.linalg.norm(C[i] - D, axis=1) < R); L[i[rm]] = 0
print(f"dashes: {rm.sum()} faces {A[i[rm]].sum():.2f} mm2 black -> skin; kept pieces (mm2): {np.sort(ar[ar >= 0.6]).round(1).tolist()}; small pieces removed: {int((ar < 0.6).sum())}")
z["l"] = L; np.savez(sys.argv[2], **z)
