"""v46_basetop.py IN OUT : the base top is slightly bowed, so fit z = quadratic(x, y) to its black up-facing faces and paint every other-coloured up-facing face on that sheet black"""
import sys, numpy as np
z = dict(np.load(sys.argv[1], allow_pickle=True)); V, F, L = z["v"].astype(float), z["f"], z["l"].copy(); T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(n, axis=1) / 2
nz = n[:, 2] / np.maximum(2 * A, 1e-12); C = T.mean(1); Q = lambda c: np.c_[np.ones(len(c)), c[:, 0], c[:, 1], c[:, 0] ** 2, c[:, 1] ** 2, c[:, 0] * c[:, 1], c[:, 0] ** 3, c[:, 1] ** 3, c[:, 0] ** 2 * c[:, 1], c[:, 0] * c[:, 1] ** 2]
k = (nz > .98) & (L == 1) & (C[:, 2] > 8.3) & (C[:, 2] < 10.8)
for _ in range(4):
    w = np.linalg.lstsq(Q(C[k]) * A[k, None] ** .5, C[k, 2] * A[k] ** .5, rcond=None)[0]; r = C[:, 2] - Q(C) @ w; k &= np.abs(r) < .15
m = (nz > .85) & (np.abs(r) < .16) & (L != 1) & (C[:, 2] < 11); print("fit residual p95", np.percentile(np.abs(r[k]), 95).round(3), "painted black mm2", A[m].sum().round(2)); L[m] = 1; z["l"] = L; np.savez(sys.argv[2], **z)
