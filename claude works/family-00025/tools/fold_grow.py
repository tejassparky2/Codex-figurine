"""Grow a colour across a smooth surface, stopping at folds (owner 2026-11-28: white leaked onto the mother's navy sleeve
by the elbow, beside the dad's T-shirt). For each face, concavity = mean height of the faces within R mm above its
tangent plane (positive in a fold). Starting from FROM_SEED faces (label SRC near SEED), grow into faces of label FR
whose concavity < T, inside BOX; those become label TO. env IN OUT SEED x,y,z BOX x0,x1,y0,y1,z0,z1 R T SRC FR TO"""
import os, numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
E = os.environ.get
z = np.load(E('IN')); V, F, L = z['v'], z['f'], z['l'].astype(int).copy()
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; fn = m.face_normals; A = m.area_faces; n = len(F)
x0, x1, y0, y1, z0, z1 = map(float, E('BOX').split(','))
box = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
R, T = float(E('R', '1.5')), float(E('T', '0.15')); SRC, FR, TO = int(E('SRC', '3')), int(E('FR', '2')), int(E('TO', '3'))
idx = np.flatnonzero(box); tr = cKDTree(c[idx]); conc = np.zeros(n)
nb = tr.query_ball_point(c[idx], R)
for k, (i, js) in enumerate(zip(idx, nb)):
    js = idx[js]; h = (c[js] - c[i]) @ fn[i]; conc[i] = np.average(h, weights=A[js])
seedp = np.array(list(map(float, E('SEED').split(','))))
a, b = m.face_adjacency.T
grow = box & ((L == SRC) | ((L == FR) & (conc < T)))
k = grow[a] & grow[b]; comp = connected_components(coo_matrix((np.ones(k.sum()), (a[k], b[k])), shape=(n, n)), directed=False)[1]
s = np.argmin(np.where(box & (L == SRC), np.linalg.norm(c - seedp, axis=1), 1e9))
sel = (comp == comp[s]) & (L == FR) & box
print('concavity pct', np.percentile(conc[box], [50, 90, 99]).round(3), '| %d -> %d: %d faces, %.1f mm2' % (FR, TO, sel.sum(), A[sel].sum()))
if E('OUT'): L[sel] = TO; np.savez(E('OUT'), v=V, f=F, l=L.astype('u1'))
np.save('renders/fold_sel.npy', sel)
