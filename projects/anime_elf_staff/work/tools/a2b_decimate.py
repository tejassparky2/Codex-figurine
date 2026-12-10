"""A2b decimate: figure_a2b.npz -> figure_a2b_1m.npz with scripts/f1/bambu_simplify.py (Bambu QEC, --count), then
l / rgb / parent / kind per new face from the nearest original face (centroid + normal agreement)."""
import sys, time, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, "../../../scripts"); from f1.bambu_simplify import simplify
t0 = time.time(); src, dst, N = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1_000_000
z = np.load(src); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
V2, F2, info = simplify(V, F, count=N); V2 = np.asarray(V2, float); F2 = np.asarray(F2, np.int64)
c = V[F].mean(1); c2 = V2[F2].mean(1)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
n2 = np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]); n2 /= np.maximum(np.linalg.norm(n2, axis=1, keepdims=True), 1e-12)
dd, jj = cKDTree(c).query(c2, k=8)
agree = np.einsum("ikj,ij->ik", n[jj], n2) > 0.3
pick = np.where(agree.any(1), jj[np.arange(len(jj)), np.argmax(agree, 1)], jj[:, 0])
out = {k: z[k][pick] for k in ("l", "rgb", "parent", "kind")}
# topology
E = np.sort(np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
print("decimated %d -> %d faces (info %s); edges used !=2 times: %d; label change vs nearest: n/a; %.0f s" % (len(F), len(F2), info, (cnt != 2).sum(), time.time() - t0))
np.savez(dst, v=V2.astype(np.float32), f=F2.astype(np.int32), **out)
