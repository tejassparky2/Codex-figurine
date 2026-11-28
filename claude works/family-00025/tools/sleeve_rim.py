"""Thin white rim left in the fold along the mother's sleeve beside the dad (28 Nov): white faces within BAND mm of the
sleeve's navy, facing toward the dad (normal x < NX), in BOX, connected to navy through such faces -> navy. IN OUT"""
import os, numpy as np, trimesh
from scipy.spatial import cKDTree
E = os.environ.get
z = np.load(E('IN')); V, F, L = z['v'], z['f'], z['l'].astype(int).copy()
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; fn = m.face_normals; A = m.area_faces
x0, x1, y0, y1, z0, z1 = map(float, E('BOX', '-26,6,-30,10,12,70').split(',')); BAND, NX = float(E('BAND', '1.0')), float(E('NX', '-0.15'))
box = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
nav = box & (L == 3); d, _ = cKDTree(c[nav]).query(c, distance_upper_bound=BAND)
sel = box & (L == 2) & np.isfinite(d) & (fn[:, 0] < NX)
print('sleeve rim white -> navy: %d faces, %.2f mm2' % (sel.sum(), A[sel].sum())); L[sel] = 3
np.save('renders/rim_sel.npy', sel); np.savez(E('OUT'), v=V, f=F, l=L.astype('u1'))
