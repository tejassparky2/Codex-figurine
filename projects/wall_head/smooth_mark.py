"""smooth_mark.py : Tripo left a small stamped ring (3 mm across) low on one finger of his right hand.  Refill only that round patch in the curve of the finger round it (L^2 = 0, 3D distance).
Tried before: plain smoothing and a refill by x-z distance (took the back of the fingertip along) flattened the tip; Taubin left the ring."""
import numpy as np, scipy.sparse as sp; from scipy.sparse.linalg import spsolve
d = dict(np.load('projects/wall_head/intake/cut.npz')); v, f = d['v'], d['f']
near = np.flatnonzero((np.linalg.norm(v - [-24.2, -32, 2], axis=1) < 6.5) & (v[:, 1] < -24)); ix = -np.ones(len(v), int); ix[near] = np.arange(len(near)); g = ix[f]; g = g[(g >= 0).all(1)]; n = len(near)
e = np.r_[g[:, :2], g[:, 1:], g[:, ::2]]; A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); A = ((A + A.T) > 0).astype(float); D = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; X = v[near]
t = np.flatnonzero(np.hypot(X[:, 0] + 24.1, X[:, 2] - 1.9) < .25); c = X[t[X[t, 1].argmin()]]; r = 1.55; print('ring at', c.round(2))      # read off the close-ups: top edge z 3.3, 2.9 mm across
L = sp.eye(n) - D; free = np.linalg.norm(X - c, axis=1) < r + .45; Q = (L.T @ L).tocsr(); R = Q[free]; Y = X.copy(); Y[free] = np.c_[tuple(spsolve(R[:, free].tocsc(), -(R[:, ~free] @ X[~free])[:, k]) for k in range(3))]
print('free', free.sum(), 'most moved', np.linalg.norm(Y - X, axis=1).max().round(2), 'mm'); v = v.copy(); v[near] = Y; d['v'] = v; np.savez('projects/wall_head/intake/mesh_cut.npz', **d)
a = dict(np.load('projects/wall_head/color_r1/work/a2c.npz')); assert (a['f'] == f).all(); a['v'] = v; np.savez('projects/wall_head/color_r1/work/a2d.npz', **a)
