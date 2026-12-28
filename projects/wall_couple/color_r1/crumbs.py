"""crumbs.py IN OUT : colour pieces under 0.9 mm2 off the eyes join what is round them; prints what is left under 12 mm2."""
import sys, numpy as np, trimesh, scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
d = dict(np.load(sys.argv[1])); v, f, l = d['v'].astype(float), d['f'], d['l'].copy(); t = trimesh.Trimesh(v, f, process=False); fi, a, c = t.face_adjacency, t.area_faces, t.triangles_center; N = 'skin black white navy blue brown gold'.split()
def P(): s = l[fi[:, 0]] == l[fi[:, 1]]; _, p = cc(sp.csr_matrix((np.ones(s.sum()), (fi[s, 0], fi[s, 1])), (len(f),) * 2), directed=False); return p, np.bincount(p, a)
p, A = P(); cr = (A[p] < .9); print('joined', len(np.unique(p[cr])))
for _ in range(300):
    e = np.r_[fi[cr[fi[:, 0]] & ~cr[fi[:, 1]]], fi[cr[fi[:, 1]] & ~cr[fi[:, 0]]][:, ::-1]]
    if not len(e): break
    l[e[:, 0]] = l[e[:, 1]]; cr[e[:, 0]] = False
p, A = P()
for q in np.flatnonzero(A < 12): m = p == q; print(N[l[np.flatnonzero(m)[0]]], A[q].round(2), np.average(c[m], axis=0, weights=a[m]).round(1))
d['l'] = l; np.savez(sys.argv[2], **d); print('closed', t.is_watertight, 'bodies', t.body_count)
