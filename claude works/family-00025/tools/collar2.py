"""2026-11-28 owner: "collar still there, remove it completely" -> run again on the bracelet-free mesh with a bigger box (BOX 2,32,68,98) and IN/OUT env.
Customer 2026-11-22: "collar is still there" (owner: remove it). Mother's navy polo collar (lapel flap left of the
baby's head, x 6..26, z 72..90 mm, front) is faired away: the navy faces of the region are re-solved as a smooth
bi-Laplacian membrane with every vertex outside the region (and the neck edge) fixed. Vertices only -- faces and labels
unchanged. env BOX "x0,x1,z0,z1". in cs_r3.npz -> out cs_r4.npz."""
import os, numpy as np, trimesh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve
X0, X1, Z0, Z1 = map(float, os.environ.get('BOX', '5,27,71,91').split(','))
z = np.load(os.environ.get('IN', 'cs_r3.npz')); V, F, L = z['v'].astype(float), z['f'], z['l']
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; n = len(V)
reg = (L == 3) & (c[:, 0] > X0) & (c[:, 0] < X1) & (c[:, 2] > Z0) & (c[:, 2] < Z1) & (c[:, 1] < float(os.environ.get('YMAX', '-5'))) & (m.face_normals[:, 1] < float(os.environ.get('NYMAX', '0.6')))
vin = np.unique(F[reg]); vout = np.unique(F[~reg]); free = np.setdiff1d(vin, vout)
e = m.edges_unique; W = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
Lap = (diags(np.asarray(W.sum(1)).ravel()) - W).tocsr()
L2 = (Lap @ Lap).tocsr()
fixed = np.setdiff1d(np.arange(n), free)
A = L2[free][:, free].tocsc(); B = L2[free][:, fixed]
Vn = V.copy()
for k in range(3): Vn[free, k] = spsolve(A, -(B @ V[fixed, k]))
mv = np.linalg.norm(Vn[free] - V[free], axis=1)
m2 = trimesh.Trimesh(Vn, F, process=False)
print('collar region %d faces, %d vertices moved: median %.2f mm, max %.2f mm; volume %.1f -> %.1f mm3; watertight %s' % (
    reg.sum(), len(free), np.median(mv), mv.max(), m.volume, m2.volume, m2.is_watertight))
np.savez(os.environ.get('OUT', 'cs_r4.npz'), v=Vn, f=F, l=L)
