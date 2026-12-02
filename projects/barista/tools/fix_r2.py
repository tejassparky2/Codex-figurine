"""Owner 2026-11-21 (Snapmaker Orca screenshot): "eyes should be black not brown, leaks in coffee, hair, moustache,
eyebrows edges not smooth and not painted".  Input tools/lab_u1.npy (from barista_150mm_black_u1.3mf, 0 white,
1 brown, 2 skin, 3 black) on tools/mesh.npz; writes tools/lab_r2.npy.
- head (z > 117): hair / brows / moustache re-drawn from the texture (grey chroma ~1 vs orange skin ~53), then the
  boundary smoothed by diffusing the hair indicator over the face graph (~0.7 mm) and removing islands;
- eyes: brown irises -> black;
- coffee: the latte surface was skin-coloured foam with black specks and a shapeless white blob -> brown crema with a
  clean white heart (the art's latte art), pointing at the viewer."""
import numpy as np, trimesh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
WHITE, BROWN, SKIN, BLACK = 0, 1, 2, 3
d = np.load('tools/mesh.npz'); V, F = d['v'], d['f']; L = np.load('tools/lab_u1.npy').astype(int)
Lt = np.load('tools/lab_tex.npy'); chroma = np.hypot(Lt[:, 1], Lt[:, 2])
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; nr = m.face_normals; ar = m.area_faces; n = len(F)
a, b = m.face_adjacency.T
G = coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
def comps(mask):
    k = mask[a] & mask[b]
    return connected_components(coo_matrix((np.ones(k.sum()), (a[k], b[k])), shape=(n, n)), directed=False)[1]
def islands(mask, lab_in, lab_out, min_area):
    comp = comps(mask & (L == lab_in)); s = mask & (L == lab_in)
    ca = np.bincount(comp[s], weights=ar[s], minlength=comp.max() + 1); t = s & (ca[comp] < min_area); L[t] = lab_out; return ar[t].sum()
# ---- head ----
head = c[:, 2] > 117
eyes_mouth = head & np.isin(L, [WHITE, BROWN])
ex = np.zeros(n, bool)                                   # keep-out: 0.6 mm around eye and mouth features
ex[eyes_mouth] = True
for _ in range(4): ex = ex | ((G @ ex.astype('f4')) > 0)
R = head & np.isin(L, [SKIN, BLACK]) & ~ex
x = np.where(chroma < 25, 1., 0.).astype('f4'); x[~R] = (L[~R] == BLACK)
Rn = diags(1 / np.maximum(np.asarray(G.sum(1)).ravel(), 1)) @ G
for _ in range(30): x = np.where(R, 0.5 * x + 0.5 * (Rn @ x), x)
before = L.copy(); L[R] = np.where(x[R] > 0.5, BLACK, SKIN)
print('head: skin->black %.1f mm2, black->skin %.1f mm2' % (ar[R & (before == SKIN) & (L == BLACK)].sum(), ar[R & (before == BLACK) & (L == SKIN)].sum()))
print('head islands: black %.1f mm2, skin %.1f mm2' % (islands(R, BLACK, SKIN, 1.5), islands(R, SKIN, BLACK, 1.5)))
eye = head & (L == BROWN) & (c[:, 2] > 127)
L[eye] = BLACK; print('eye irises brown -> black: %.2f mm2' % ar[eye].sum())
# ---- coffee ----
S = (L == SKIN) & (c[:, 0] < -5) & (c[:, 0] > -35) & (c[:, 2] > 98) & (c[:, 2] < 110) & (nr[:, 2] > 0.3)
comp = comps(S); j = np.argmin(np.where(S, np.linalg.norm(c - (-16.4, -18.1, 105.0), axis=1), 1e9)); foam = S & (comp == comp[j])
P = c[foam]; mu = np.average(P, 0, ar[foam]); nrm = np.average(nr[foam], 0, ar[foam]); nrm /= np.linalg.norm(nrm)
dist = (c - mu) @ nrm; rad = np.linalg.norm((c - mu) - np.outer(dist, nrm), axis=1)
Rf = np.percentile(rad[foam], 99.5)
disc = (np.abs(dist) < 0.35) & (rad < Rf + 0.05) & (nr @ nrm > 0.8)
print('coffee disc: radius %.2f mm, %.1f mm2 (was skin %.1f, white %.1f, black %.1f, brown %.1f)' % (
    Rf, ar[disc].sum(), *[ar[disc & (L == k)].sum() for k in (SKIN, WHITE, BLACK, BROWN)]))
fwd = np.array([0, -1., 0]); fwd -= (fwd @ nrm) * nrm; fwd /= np.linalg.norm(fwd); side = np.cross(nrm, fwd)
q = c - mu; u, w = q @ side, q @ fwd                       # w > 0 toward the viewer
s = 0.52 * Rf; X, Y = u / s, -(w - 0.10 * Rf) / s          # heart point toward the viewer
heart = (X**2 + Y**2 - 1)**3 - X**2 * Y**3 < 0
L[disc] = BROWN; L[disc & heart] = WHITE
print('coffee: brown crema %.1f mm2, white heart %.1f mm2' % (ar[disc & ~heart].sum(), ar[disc & heart].sum()))
np.save('tools/lab_r2.npy', L.astype('u1'))
