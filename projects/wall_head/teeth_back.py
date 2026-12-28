"""teeth_back.py : the row of teeth hangs free in front of the mouth; leaning back 45 degrees its back lower edge starts in the air and the slicer puts supports on the teeth.  Fill the pocket behind it (red, seen from nowhere in front):
a wedge from the back lower edge of the teeth that falls backwards at 42 degrees into the tongue.  IN work/final2.npz -> ready/r2/n.npz (z from 0)."""
import numpy as np, manifold3d as m3, trimesh
from pathlib import Path; from scipy.spatial import cKDTree
d = np.load('projects/wall_head/ready/r1/n.npz'); v, f, l = d['v'], d['f'], d['l']; w = np.unique(f[(l == 2)]); W = v[w]; W = W[(W[:, 2] < 38) & (W[:, 1] < -25)]
X = np.arange(-7.0, 9.6, .5); yb, zb = [], []
for x in X: q = W[abs(W[:, 0] - x) < .4]; zb.append(np.quantile(q[:, 2], .01)); r = q[(q[:, 2] > zb[-1] + .4) & (q[:, 2] < zb[-1] + 1.8)]; yb.append(np.quantile(r[:, 1], .97))
k = np.ones(5) / 5; sm = lambda a: np.convolve(np.pad(a, 2, mode='edge'), k, 'valid'); yb, zb = sm(np.array(yb)), sm(np.array(zb)); print('back of the teeth y', yb.min().round(1), yb.max().round(1), 'lower edge z', zb.min().round(1), zb.max().round(1))
P = []
for x, y, z in zip(X, yb, zb): y0 = y - .55; z0 = z - .02; P.append([(x, y0, z0), (x, -21.5, z0 - .9 * (-21.5 - y0)), (x, -21.5, 37), (x, y0, 37)])
P = np.array(P); n = len(X); V = P.reshape(-1, 3); F = [(0, 1, 2), (0, 2, 3)]
for i in range(n - 1):
    for j in range(4): a, b, c, e = 4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j; F += [(a, c, b), (a, e, c)]
q = 4 * (n - 1); F += [(q, q + 2, q + 1), (q, q + 3, q + 2)]; t = trimesh.Trimesh(V, F, process=False); t.fix_normals(); print('wedge closed', t.is_watertight, round(t.volume), 'mm3')
M = lambda a, b: m3.Manifold(m3.Mesh(np.asarray(a, np.float32), np.asarray(b, np.uint32))); A, B = M(v, f), M(t.vertices, t.faces); U = A + B; U = max(U.decompose(), key=lambda p: p.volume()); g = U.to_mesh(); V2, F2 = np.asarray(g.vert_properties)[:, :3].astype(float), np.asarray(g.tri_verts)
s = trimesh.Trimesh(V2, F2, process=False); c = s.triangles_center; D, i = cKDTree(v[f].mean(1)).query(c, workers=-1); L = l[i].copy()
new = (c[:, 0] > -8) & (c[:, 0] < 10.5) & (c[:, 1] > -33.5) & (c[:, 1] < -20) & (c[:, 2] > 18) & (c[:, 2] < 38) & (np.abs(trimesh.proximity.signed_distance(trimesh.Trimesh(t.vertices, t.faces, process=False), c) if False else np.zeros(len(c))) < 1) & (D > .0005)
# faces that lie on a wedge plane and not on the old skin of the mouth
P0 = trimesh.Trimesh(v, f, process=False); j = np.flatnonzero(new); dist = trimesh.proximity.closest_point(P0, c[j])[1]; L[j[dist > .0008]] = 3; print("new faces", (dist > .0008).sum(), 'added', round((U.volume() - A.volume())), 'mm3 | closed', s.is_watertight, 'bodies', s.body_count, 'faces', len(F2))
Path('projects/wall_head/ready/r2').mkdir(parents=True, exist_ok=True); np.savez('projects/wall_head/ready/r2/n.npz', v=V2, f=F2, l=L)
