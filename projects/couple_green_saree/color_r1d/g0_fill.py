"""r1d G0: smooth the r1b glasses fuse fill GEOMETRY (BRIEF item 2): Taubin (lambda 0.5 / mu -0.53, uniform umbrella)
on the vertices that touch ONLY fill faces (src < 0 & ~cap); every vertex of a frame / face / cap face is fixed, so the
fill's seam with the rims and the face (its manifold3d intersection curve) does not move and the mesh stays watertight.
Removes the marching-cubes / rim-pixel steps seen from yaw +-60 / +-90.  Topology and labels unchanged.
usage: g0_fill.py in.npz out.npz [iters=120]"""
import sys, json, time
import numpy as np
from scipy.sparse import coo_matrix, diags
sys.path.insert(0, __import__("os").path.dirname(__file__))
import r1d
t0 = time.time()
z = dict(np.load(sys.argv[1])); it = int(sys.argv[3]) if len(sys.argv) > 3 else 120
V = z["v"].astype(float); F = z["f"].astype(np.int64)
fill = (z["src"] < 0) & ~z["cap"]
fixed = np.zeros(len(V), bool); fixed[F[~fill].ravel()] = True
mov = np.zeros(len(V), bool); mov[F[fill].ravel()] = True; mov &= ~fixed
i = np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]]; j = np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]]
sel = mov[i]
A = coo_matrix((np.ones(sel.sum()), (i[sel], j[sel])), shape=(len(V), len(V))).tocsr()
A.data[:] = 1.0
deg = np.asarray(A.sum(1)).ravel(); Wn = diags(1.0 / np.maximum(deg, 1)) @ A
idx = np.flatnonzero(mov); P = V.copy(); P0 = V[idx].copy()
for k in range(it):
    for lam in (0.5, -0.53):
        Lp = Wn @ P - P
        P[idx] += lam * Lp[idx]
dmove = np.linalg.norm(P[idx] - P0, axis=1)
z["v"] = P.astype(z["v"].dtype)
np.savez(sys.argv[2], **z)
rep = {"fill_faces": int(fill.sum()), "moved_vertices": int(mov.sum()), "iters": it,
       "move_mm_p50_p99_max": np.round(np.percentile(dmove, [50, 99, 100]), 3).tolist(), "seconds": round(time.time() - t0, 1)}
json.dump(rep, open(sys.argv[2] + ".json", "w"), indent=1); print(json.dumps(rep))
