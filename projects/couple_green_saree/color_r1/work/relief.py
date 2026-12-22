"""relief map: per-vertex height of the surface above a Laplacian-smoothed copy of itself (band-pass), on a face subset.
relief(V, F, fmask, iters) -> per-vertex relief (nan off the subset), vertex normals."""
import numpy as np
from scipy.sparse import coo_matrix, diags


def vnormals(V, F):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)


def relief(V, F, fmask, iters=40, lam=0.5):
    Fs = F[fmask]
    vid = np.unique(Fs)
    mp = -np.ones(len(V), np.int64); mp[vid] = np.arange(len(vid))
    G = mp[Fs]
    i = np.r_[G[:, 0], G[:, 1], G[:, 2], G[:, 1], G[:, 2], G[:, 0]]
    j = np.r_[G[:, 1], G[:, 2], G[:, 0], G[:, 0], G[:, 1], G[:, 2]]
    A = coo_matrix((np.ones(len(i)), (i, j)), shape=(len(vid),) * 2).tocsr()
    A.data[:] = 1.0
    d = np.asarray(A.sum(1)).ravel()
    P = diags(1.0 / np.maximum(d, 1)) @ A
    X = V[vid].copy()
    for _ in range(iters):
        X = X + lam * (P @ X - X)
    n = vnormals(V, F)[vid]
    r = np.full(len(V), np.nan)
    r[vid] = ((V[vid] - X) * n).sum(1)
    return r
