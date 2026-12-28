"""ball.py IN OUT : after eye_cut.py on a model with real eyeballs: white and black belong ON the ball, what the design laid on the lid beside it goes back to skin (seen only from 45 degrees: the couple's inner corners, 2026-12-28).
The ball = the smooth clay round the iris up to the fold with the lids (flood over edges under --deg).  A sphere fit was tried first and failed: these balls are not round."""
import sys, numpy as np, trimesh, scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc; from scipy.spatial import cKDTree
d = dict(np.load(sys.argv[1])); v, f, l = d['v'].astype(float), d['f'], d['l'].copy(); t = trimesh.Trimesh(v, f, process=False); c, n, a = t.triangles_center, t.face_normals, t.area_faces; fi, an = t.face_adjacency, np.degrees(t.face_adjacency_angles)
EYE = {'himL': (-24, 180.5), 'himR': (-6.4, 180), 'herL': (12.3, 161), 'herR': (25.9, 166.6)}
px = .02407; INNER = {'himL': (-24 + (472 - 270) * px, 180.5 - (365 - 270) * px), 'himR': (-5 + (31 - 270) * px, 180.5 - (395 - 270) * px), 'herL': (11.5 + (474 - 270) * px, 161 - (300 - 270) * px)}
keep = np.zeros(len(f), bool)
for k, (x, z) in EYE.items():
    r2 = np.hypot(c[:, 0] - x, c[:, 2] - z); near = (r2 < 6.6) & (c[:, 1] < 9); s0 = np.flatnonzero((r2 < .8) & (n[:, 1] < -.5) & np.isin(l, (1, 2))); s0 = s0[c[s0, 1].argmin()]; o = []
    for deg in (12, 16, 20, 26, 34):
        e = near[fi[:, 0]] & near[fi[:, 1]] & (an < deg); _, p = cc(sp.csr_matrix((np.ones(e.sum()), (fi[e, 0], fi[e, 1])), (len(f),) * 2), directed=False); o.append(p == p[s0])
    A = [a[q].sum().round(1) for q in o]; i = 0; ball = o[i]
    m = near & ~ball & (l == 1)         # holes in the flood (single rough triangles) belong to the ball when the ball is all round them
    T = cKDTree(c[ball]); h = np.flatnonzero(near & ~ball); q, j = T.query(c[h]); hole = h[(q < .05) & ((n[h] * n[np.flatnonzero(ball)[j]]).sum(1) > .985)]; ball[hole] = True
    w = near & ~ball & (l == 2); lash = w & (c[:, 2] > z + 1.2); l[lash] = 1; l[w & ~lash] = 0; b = near & ~ball & (l == 1) & (c[:, 2] < z - 1.6) & (r2 < 4.3) & (np.abs(c[:, 0] - x) < 2.6); l[b] = 0; g = ball & (l == 0); l[g] = 2
    if k in INNER:                       # below the inner corner no lash
        ix, iz = INNER[k]; b2 = near & ~ball & (l == 1) & (np.hypot(c[:, 0] - ix, c[:, 2] - iz) < 2.6) & (c[:, 2] < iz - .05); l[b2] = 0; print('   lash under the inner corner', a[b2].sum().round(2))
    keep |= ball
    print(k, 'ball mm2 at 12..34 deg', A, 'used', i, '| white off the ball', a[w].sum().round(2), '| black off it below', a[b].sum().round(2), '| bare ball -> white', a[g].sum().round(2))
d['l'] = l; d['protect'] = keep          # only the ball keeps its drawn lines; lash ends and lids are smoothed by edge_finish
np.savez(sys.argv[2], **d)
