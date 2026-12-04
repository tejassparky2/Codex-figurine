"""Couple r4: specks on the bride's teeth edge. Inside the objects.json teeth zone, every connected same-label piece
under MIN mm2 takes the label it shares the longest border with (decal_refine's speck rule), repeated.
usage: teeth_specks.py part.npz out.npz objects.json [MIN=0.1]"""
import json, sys, numpy as np, trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
zin, zout, oj = sys.argv[1:4]; MIN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.1
z = dict(np.load(zin)); v = z['v'].astype(float); f = z['f']; L = z['l'].astype(np.int64).copy()
x0, x1, y0, y1, z0, z1 = json.load(open(oj))['boundaries'][0]['zone']
c = v[f].mean(1); inz = (c[:, 0] > x0 - 1) & (c[:, 0] < x1 + 1) & (c[:, 1] > y0 - 1) & (c[:, 1] < y1 + 1) & \
    (c[:, 2] > z0 - 1) & (c[:, 2] < z1 + 1)
sub = np.flatnonzero(inz); m = trimesh.Trimesh(v, f[sub], process=False)
fa, fb = m.face_adjacency.T; ev = m.face_adjacency_edges; EL = np.linalg.norm(m.vertices[ev[:, 0]] - m.vertices[ev[:, 1]], axis=1)
l = L[sub]; K = int(L.max()) + 1; n = len(sub); fixed = 0
for _ in range(8):
    same = l[fa] == l[fb]
    nc, cc = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    ar = np.bincount(cc, weights=m.area_faces, minlength=nc)
    small = ar < MIN
    d = ~same
    B = coo_matrix((np.r_[EL[d], EL[d]], (np.r_[cc[fa[d]], cc[fb[d]]], np.r_[l[fb[d]], l[fa[d]]])), shape=(nc, K)).toarray()
    small &= B.sum(1) > 0
    if not small.any():
        break
    chg = small[cc]; l[chg] = B.argmax(1)[cc[chg]]; fixed += chg.sum()
L[sub] = l; z['l'] = L.astype(z['l'].dtype); np.savez(zout, **z)
print('teeth zone: %d faces, %d relabelled (pieces < %.2f mm2)' % (n, fixed, MIN))
