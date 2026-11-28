"""Gentle Taubin smoothing of a narrow band across an arm (the seam where a new hand piece meets the old forearm):
vertices of faces with t in (T0, T1) along ARM from C and radius < RAD; uniform umbrella weights (robust to the long thin
triangles a boolean leaves), lambda 0.5 / mu -0.53, ITER passes; band edge vertices stay fixed. IN OUT"""
import os, numpy as np, trimesh
from scipy.sparse import coo_matrix, diags
E = os.environ.get; vec = lambda k: np.array(list(map(float, E(k).split(','))))
z = np.load(E('IN')); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l']
C, ax = vec('C'), vec('ARM'); ax /= np.linalg.norm(ax); T0, T1, RAD = float(E('T0')), float(E('T1')), float(E('RAD', '9'))
c = V[F].mean(1); t = (c - C) @ ax; r = np.linalg.norm((c - C) - np.outer(t, ax), axis=1)
reg = (t > T0) & (t < T1) & (r < RAD) & (L == 0)
free = np.setdiff1d(np.unique(F[reg]), np.unique(F[~reg])); n = len(V)
e = trimesh.Trimesh(V, F, process=False).edges_unique
W = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
deg = np.asarray(W.sum(1)).ravel(); Wf = W[free]
V0 = V.copy()
for it in range(int(E('ITER', '20'))):
    for lam in (0.5, -0.53):
        avg = (Wf @ V) / deg[free, None]; V[free] += lam * (avg - V[free])
mv = np.linalg.norm(V[free] - V0[free], axis=1); m = trimesh.Trimesh(V, F, process=False)
print('band %d faces, %d vertices smoothed: median %.3f max %.3f mm | watertight %s' % (reg.sum(), len(free), np.median(mv), mv.max(), m.is_watertight))
np.savez(E('OUT'), v=V, f=F.astype(np.int32), l=L)
