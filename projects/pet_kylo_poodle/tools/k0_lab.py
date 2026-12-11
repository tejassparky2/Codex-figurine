"""Face Lab from intake/mesh.npz vertex rgb -> work/face_lab.npy; print clusters of dark faces (nose, mouth, irises)."""
import numpy as np
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
z = np.load("intake/mesh.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)
def lab(rgb):
    c = rgb / 255.0; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.c_[116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])]
L = lab(z["rgb"].astype(float)); FL = L[F].mean(1).astype(np.float32); np.save("work/face_lab.npy", FL)
C = V[F].mean(1)
print("bbox", V.min(0).round(1), V.max(0).round(1))
for name, m in (("L<25", FL[:, 0] < 25), ("cream L>65 chroma<35", (FL[:, 0] > 65) & (np.hypot(FL[:, 1], FL[:, 2]) < 35))):
    idx = np.where(m)[0]
    e = np.r_[F[idx][:, [0, 1]], F[idx][:, [1, 2]], F[idx][:, [2, 0]]]
    # connect faces sharing a vertex
    vid = F[idx].ravel(); fid = np.repeat(np.arange(len(idx)), 3)
    A = coo_matrix((np.ones(len(vid)), (fid, vid)), shape=(len(idx), len(V))).tocsr()
    n, cc = connected_components(A @ A.T, directed=False)
    sz = np.bincount(cc); order = np.argsort(-sz)[:8]
    print(name, len(idx))
    for k in order:
        p = C[idx[cc == k]]; print("   n", sz[k], "ctr", p.mean(0).round(1), "ext", np.ptp(p, 0).round(1))
for q in (10, 50, 90): print("pct", q, np.percentile(FL, q, axis=0).round(1))
