"""f1.py : after tex_cut: the top of the seat is gold right up to the hips, stray pieces join their part (white under the bow -> blue, brown lash corner -> black, skin at his ankles -> black)."""
import numpy as np, trimesh, scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
W = 'projects/wall_couple/color_r1/work/'; d = dict(np.load(W + 'a1.npz')); v, f, l = d['v'], d['f'], d['l'].copy(); t = trimesh.Trimesh(v, f, process=False); c, n, a = t.triangles_center, t.face_normals, t.area_faces; fi = t.face_adjacency
top = (n[:, 2] > .97) & (np.abs(c[:, 2] - 65.9) < .45) & (np.abs(c[:, 0]) < 77) & (l != 0); print('seat top -> gold', a[top & (l != 6)].sum().round(1), 'mm2'); l[top] = 6
s = l[fi[:, 0]] == l[fi[:, 1]]; _, p = cc(sp.csr_matrix((np.ones(s.sum()), (fi[s, 0], fi[s, 1])), (len(f),) * 2), directed=False); A = np.bincount(p, a)
for q in np.flatnonzero(A < 9):
    m = np.flatnonzero(p == q); g = np.average(c[m], axis=0, weights=a[m]); k = l[m[0]]; to = None
    if k == 2 and g[2] < 140 and g[2] > 60: to = 4
    if k == 5 and g[2] > 150: to = 1
    if k == 0 and g[2] < 25 and g[0] < 0: to = 1
    if to is None and A[q] < 6 and not (k == 2 and g[2] > 150):
        e = fi[(p[fi] == q).sum(1) == 1]; o = l[np.where(p[e[:, 0]] == q, e[:, 1], e[:, 0])]; to = np.bincount(o).argmax()
    if to is not None: l[m] = to; print('piece', 'skin black white navy blue brown gold'.split()[k], A[q].round(1), g.round(0), '->', to)
d['l'] = l; np.savez(W + 'a2.npz', **d)
