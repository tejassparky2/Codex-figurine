"""Owner 2026-11-28 (dad's left arm printed navy, seen from behind). After backgrow.py turned the arm's back white, the
arm's inner side (facing the mother, normals toward +x) is still navy. Navy faces within BAND mm of the new white arm
whose normal points to +x (> NX) and that are connected to the white arm through such faces -> white.
IN cs_r7.npz OUT cs_r8.npz"""
import os, numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
BAND, NX = float(os.environ.get('BAND', '6')), float(os.environ.get('NX', '0.35'))
z = np.load(os.environ.get('IN', 'cs_r7.npz')); V, F, L = z['v'], z['f'], z['l'].astype(int).copy()
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; fn = m.face_normals; A = m.area_faces; n = len(F)
z0 = np.load('cs_r6b.npz')['l'].astype(int); arm = (L == 2) & (z0 == 3)          # faces backgrow turned white
d, _ = cKDTree(c[arm]).query(c, distance_upper_bound=BAND)
cand = (L == 3) & np.isfinite(d) & (fn[:, 0] > NX) & (c[:, 1] > 0)
a, b = m.face_adjacency.T; grow = (cand | arm); k = grow[a] & grow[b]
comp = connected_components(coo_matrix((np.ones(k.sum()), (a[k], b[k])), shape=(n, n)), directed=False)[1]
keep = cand & np.isin(comp, np.unique(comp[arm]))
print('arm inner side navy -> white: %d faces, %.1f mm2' % (keep.sum(), A[keep].sum()))
L[keep] = 2
np.savez(os.environ.get('OUT', 'cs_r8.npz'), v=V, f=F, l=L.astype('u1'))
