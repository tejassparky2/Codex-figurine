"""color_r1b b3 (owner: "Even boy hair edges ... looks weird"; circled the forehead under the curls): low-relief curl
squiggles are sculpted INTO the forehead below the black curls and print in skin colour (renders/boy_before.png).
The art has a clean curly fringe edge above the sunglasses.  CLAY: Taubin-smooth (lambda 0.6 / mu -0.62, N iterations)
every boy vertex whose faces are all skin in the forehead box (intake: 14 < x < 40, 141.5 < z < 153.5, front: y < -18,
vertex normal . -y > 0.2); vertices touching hair black, the sunglasses or other colours stay fixed, so the hair clay
and its paint edge do not move.  Vertex moves only.  PAINT: unchanged; afterwards the hair|skin edge is checked on the
grey clay (look_boy.py).
usage: b3_boy_fringe.py in.npz out.npz [iters=300]"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(2, "scripts")
import numpy as np, job
from scipy.sparse import coo_matrix, diags

t0 = time.time()
z = dict(np.load(sys.argv[1])); N = int(sys.argv[3]) if len(sys.argv) > 3 else 300
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); P = z["person"].astype(np.int64)
prot = z["protect"].astype(bool)
X = V @ Rz.T + np.array([0, 0, 1.0])
skinB = (P == 1) & (L == job.SKIN) & ~prot
vskin = np.zeros(len(V), bool); vskin[F[skinB].ravel()] = True
vbad = np.zeros(len(V), bool); vbad[F[~skinB].ravel()] = True
fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
vn = np.zeros_like(X)
for k in range(3):
    np.add.at(vn, F[:, k], fn)
vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
box = (X[:, 0] > 14) & (X[:, 0] < 40) & (X[:, 2] > 141.5) & (X[:, 2] < 153.5) & (X[:, 1] < -18) & (-vn[:, 1] > 0.2)
idx = np.flatnonzero(vskin & ~vbad & box)
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]])
Adj = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(V), len(V))).tocsr(); Adj.data[:] = 1
Wm = diags(1 / np.maximum(np.asarray(Adj.sum(1)).ravel(), 1)) @ Adj
X0 = X.copy()
for _ in range(N):
    for lam in (0.6, -0.62):
        M = Wm @ X
        X[idx] += lam * (M[idx] - X[idx])
mv = np.linalg.norm(X - X0, axis=1)
z["v"] = ((X - np.array([0, 0, 1.0])) @ Rz).astype(np.float32)
np.savez(sys.argv[2], **z)
info = {"vertices": int(len(idx)), "move_mm_p50_p99_max": np.percentile(mv[idx], [50, 99, 100]).round(3).tolist(),
        "seconds": round(time.time() - t0, 1)}
print(json.dumps(info)); json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"))
