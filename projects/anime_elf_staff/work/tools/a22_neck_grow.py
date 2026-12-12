"""Thicken the bare neck (owner 2026-12-12: "neck was broken while removing support it was so fragile").
Skin vertices on the neck wall (near-horizontal normals, within R of the neck axis, z band) move out along smoothed
normals; the growth is relaxed with every non-neck vertex held at 0, so it blends into collar and jaw with no step.
Usage: a22_neck_grow.py src.npz dst.npz grow_mm"""
import sys, numpy as np, scipy.sparse as sp
sys.path.insert(0, "work/tools"); from a20_strengthen import vnormals
src, dst, g = sys.argv[1], sys.argv[2], float(sys.argv[3])
AXC = np.array([1.8, 0.1]); R = 7.0; Z0, Z1 = 83.0, 92.0
z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"]; L = z["l"]; n = len(V)
skin = np.zeros(n, bool); notskin = np.zeros(n, bool)
for k in range(3):
    skin[F[L == 0, k]] = True; notskin[F[L != 0, k]] = True
N = vnormals(V, F)
I = np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]]; J = np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]]
A = sp.coo_matrix((np.ones(len(I)), (I, J)), shape=(n, n)).tocsr(); A.data[:] = 1.0
Wm = sp.diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
for _ in range(3):
    N = Wm @ N; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
r = np.linalg.norm(V[:, :2] - AXC, axis=1)
cand = skin & ~notskin & (r < R) & (V[:, 2] > Z0) & (V[:, 2] < Z1) & (np.abs(N[:, 2]) < 0.6) & ((V[:, :2] - AXC) * N[:, :2]).sum(1).__gt__(0)
mag = np.where(cand, g, 0.0)
for _ in range(60):
    mag = np.where(cand, Wm @ mag, 0.0); mag[cand] = np.maximum(mag[cand], 0)
    mag = np.where(cand, 0.5 * mag + 0.5 * g * cand, 0.0) if _ < 30 else mag
z["v"] = (V + N * mag[:, None]).astype(z["v"].dtype); np.savez(dst, **z)
print(f"neck: {cand.sum()} verts, growth max {mag.max():.2f} mm, mean {mag[cand].mean():.2f} mm")
