"""Bi-Laplacian fairing of a region (owner 2026-11-28: "It's round neck so there should not be any crease collar
anything just smooth round neck"). Faces with label in LABS whose centroid is in BOX are re-solved as a smooth membrane;
every vertex on a face outside the region stays fixed. Vertices only (faces/labels unchanged).
env IN OUT BOX x0,x1,y0,y1,z0,z1 LABS 0,3. Reports the largest move and the closest approach to faces outside the box
region that it moved toward (self-intersection guard: min distance from moved vertices to the baby, labels in GUARD)."""
import os, numpy as np, trimesh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
E = os.environ.get
z = np.load(E('IN')); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l']
x0, x1, y0, y1, z0, z1 = map(float, E('BOX').split(',')); labs = [int(t) for t in E('LABS', '0,3').split(',')]
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; n = len(V)
reg = np.isin(L, labs) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
free = np.setdiff1d(np.unique(F[reg]), np.unique(F[~reg]))
e = m.edges_unique; W = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
Lp = (diags(np.asarray(W.sum(1)).ravel()) - W).tocsr(); L2 = (Lp @ Lp).tocsr()
fixed = np.setdiff1d(np.arange(n), free); A = L2[free][:, free].tocsc(); B = L2[free][:, fixed]
Vn = V.copy()
for k in range(3): Vn[free, k] = spsolve(A, -(B @ V[fixed, k]))
mv = np.linalg.norm(Vn[free] - V[free], axis=1)
other = np.unique(F[~reg & (np.linalg.norm(c - c[reg].mean(0), axis=1) < 40)])
other = np.setdiff1d(other, np.unique(F[reg]))
d, _ = cKDTree(Vn[other]).query(Vn[free]); d0, _ = cKDTree(V[other]).query(V[free])
m2 = trimesh.Trimesh(Vn, F, process=False)
print('region %d faces, %d vertices moved: median %.2f max %.2f mm | min gap to other surfaces %.2f mm (was %.2f) | watertight %s, volume %.1f -> %.1f' % (
    reg.sum(), len(free), np.median(mv), mv.max(), d.min(), d0.min(), m2.is_watertight, m.volume, m2.volume))
np.savez(E('OUT'), v=Vn, f=F.astype(np.int32), l=L)
