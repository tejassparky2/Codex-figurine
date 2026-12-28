"""on_y.py : small colour crumbs join their neighbours (final2.npz), then the head sits on the real sign parts (w/s/*.npz) -> on_y.npz + check that nothing cuts into the Y."""
import json, numpy as np, scipy.sparse as sp, trimesh, manifold3d as m3; from scipy.sparse.csgraph import connected_components as cc
W = 'projects/wall_head/color_r1/work/'; d = dict(np.load(W + 'final.npz')); v, f, l = d['v'], d['f'], d['l'].copy(); t = trimesh.Trimesh(v, f, process=False); fi = t.face_adjacency; a = t.area_faces
for lim in (.3,):
    s = l[fi[:, 0]] == l[fi[:, 1]]; _, p = cc(sp.csr_matrix((np.ones(s.sum()), (fi[s, 0], fi[s, 1])), (len(f),) * 2), directed=False); cr = np.bincount(p, a)[p] < lim; n0 = len(np.unique(p[cr]))
    for _ in range(200):
        e = np.r_[fi[cr[fi[:, 0]] & ~cr[fi[:, 1]]], fi[cr[fi[:, 1]] & ~cr[fi[:, 0]]][:, ::-1]]
        if not len(e): break
        l[e[:, 0]] = l[e[:, 1]]; cr[e[:, 0]] = False
print('crumbs joined', n0); d['l'] = l; np.savez(W + 'final2.npz', **d)
D = 'projects/studio_wall/w/s/'; info = json.load(open(D + 'sign.json'))['pieces']; V, F, L = [], [], []; k = 0; rim = None
for n in ('arm_left', 'arm_right', 'stem'):
    b = info[n]['bounds']; c = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 20.])
    for col, q in (('black', 1), ('brown', 5), ('gold', 4), ('light', 2)):
        try: m = np.load(D + f'{n}_{col}.npz')
        except FileNotFoundError: continue
        w = m['v'] + c; w = np.c_[w[:, 0], -w[:, 2], w[:, 1]]; V.append(w); F.append(m['f'] + k); L.append(np.full(len(m['f']), q)); k += len(w)
Y = np.concatenate(V); print('Y size', (Y.max(0) - Y.min(0)).round(1), 'front of the Y', -Y[:, 1].min(), 'top', Y[:, 2].max().round(2))
h = v + [-99., -13.12, Y[:, 2].max() - 5.32 + .15]; np.savez(W + 'on_y.npz', v=np.concatenate([Y, h]), f=np.concatenate(F + [f + k]), l=np.concatenate(L + [l]))
low = h[(h[:, 2] < Y[:, 2].max())]; print('finger inner side stands', (-low[:, 1]).min().round(2), 'mm from the wall; Y front', round(-Y[:, 1].min(), 2), 'mm; fingers reach', (Y[:, 2].max() - h[:, 2].min()).round(2), 'mm down; hands x', h[:, 0].min().round(1), h[:, 0].max().round(1), 'arm top x', Y[Y[:, 2] > Y[:, 2].max() - .5][:, 0].min().round(1), Y[Y[:, 2] > Y[:, 2].max() - .5][:, 0][Y[Y[:, 2] > Y[:, 2].max() - .5][:, 0] < 0].max().round(1))
