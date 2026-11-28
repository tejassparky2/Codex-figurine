"""Owner 2026-11-28 "no crease collar anything, just smooth round neck": bi-Laplacian fairing of a band of skin + navy
round the mother's whole neckline: signed height s to the round-neck curve (same U/back blend as round_neck.py) in
(-BELOW, +ABOVE) mm, within RAD mm (horizontal) of the neck axis, away from the baby's head (sphere BABY r). Vertices
only. IN OUT; neckline params ZC XC HW ZS ZB YB0 YBW AXIS."""
import os, numpy as np, trimesh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve
E = os.environ.get
z = np.load(E('IN')); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
ZC, XC, HW, ZS, ZB = [float(E(k)) for k in ('ZC', 'XC', 'HW', 'ZS', 'ZB')]
AX = np.array(list(map(float, E('AXIS', '27,2').split(','))))
def sfun(P):
    zu = ZC + (ZS - ZC) * np.clip((P[:, 0] - XC) / HW, -1, 1) ** 2
    w = np.clip((P[:, 1] - float(E('YB0', '6'))) / float(E('YBW', '10')), 0, 1)
    return P[:, 2] - ((1 - w) * zu + w * ZB)
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; n = len(V)
bc = np.array(list(map(float, E('BABY', '40,-25,72,20').split(','))))
s = sfun(c); r = np.hypot(c[:, 0] - AX[0], c[:, 1] - AX[1])
reg = np.isin(L, [0, 3]) & (s > -float(E('BELOW', '9'))) & (s < float(E('ABOVE', '1.2'))) & (r < float(E('RAD', '24'))) \
      & (np.linalg.norm(c - bc[:3], axis=1) > bc[3]) & (c[:, 2] > 60)
free = np.setdiff1d(np.unique(F[reg]), np.unique(F[~reg]))
e = m.edges_unique; W = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
Lp = (diags(np.asarray(W.sum(1)).ravel()) - W).tocsr(); L2 = (Lp @ Lp).tocsr()
fixed = np.setdiff1d(np.arange(n), free); A = L2[free][:, free].tocsc(); B = L2[free][:, fixed]
Vn = V.copy()
for k in range(3): Vn[free, k] = spsolve(A, -(B @ V[fixed, k]))
mv = np.linalg.norm(Vn[free] - V[free], axis=1); m2 = trimesh.Trimesh(Vn, F, process=False)
print('band %d faces, %d vertices moved: median %.2f, max %.2f mm | watertight %s | volume %.1f -> %.1f' % (reg.sum(), len(free), np.median(mv), mv.max(), m2.is_watertight, m.volume, m2.volume))
np.save('renders/band_sel.npy', reg); np.savez(E('OUT'), v=Vn, f=F.astype(np.int32), l=L.astype('u1'))
# clearance to the baby: moved vertices vs faces inside the baby sphere that were not faired
from scipy.spatial import cKDTree
bf = (~reg) & (np.linalg.norm(c - bc[:3], axis=1) < bc[3] + 6)
if bf.any():
    tri = Vn[F[bf]]; pts = np.r_[tri.reshape(-1, 3), tri.mean(1)]
    d1, _ = cKDTree(pts).query(Vn[free]); d0, _ = cKDTree(V[F[bf]].reshape(-1, 3)).query(V[free])
    print('closest faired vertex to the baby head: %.2f mm (before %.2f)' % (d1.min(), d0.min()))
