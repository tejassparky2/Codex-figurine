"""Clean colour edges by cutting triangles along a smooth boundary curve (geometry unchanged, still watertight).

Run inside <job>/print_maroon*:  python ../../maroon_refine.py      (after maroon_paint.py)
Reads bust_r.npz + labels_true.npy, writes bust_rf.npz (v, f) + labels_true_rf.npy.

Why: Tripo meshes have long sliver triangles (~0.5 mm) on brows / beard / lips; a per-triangle colour can only
change at triangle edges, so every colour boundary is a sawtooth however the labels are smoothed (2026-11-18).
Method: each filament's share is averaged onto the vertices (area-weighted, a few 1-ring passes) -> each vertex
gets the filament with the largest share. Every triangle whose corners disagree is cut where the two filaments'
shares are equal (point on each edge, shared by both neighbours -> conforming, no T-junctions); a three-filament
triangle is cut through its centroid. New vertices lie on the original edges, so the surface is the same.
Tiny features smaller than a triangle (eye shine dots) keep their own colour: if a triangle's colour is not one of
its corners' colours, it is cut for conformity but every piece keeps the triangle's colour.
"""
import os, sys, numpy as np
from scipy.sparse import csr_matrix, diags
sys.path.insert(0, '../../../scripts'); import meshutil

d = np.load('bust_r.npz'); v, f = d['v'].astype(float), d['f'].astype(np.int64)
lab = np.load(os.environ.get('LABELS_IN', 'labels_true.npy')).astype(np.int64)
NP = int(lab.max()) + 1; nv, n = len(v), len(f); area = meshutil.face_areas(v, f)
ITER = int(os.environ.get('REFINE_ITER', '0'))   # 2 ate thin eye-white crescents (2026-11-18)
ev = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
Av = csr_matrix((np.ones(2 * len(ev)), (np.r_[ev[:, 0], ev[:, 1]], np.r_[ev[:, 1], ev[:, 0]])), shape=(nv, nv))
Av.data[:] = 1.0; Av = Av + diags(np.ones(nv)); Av = diags(1.0 / np.asarray(Av.sum(1)).ravel()) @ Av
Fv = csr_matrix((np.repeat(area, 3), (f.ravel(), np.repeat(np.arange(n), 3))), shape=(nv, n))
Fv = diags(1.0 / np.maximum(np.asarray(Fv.sum(1)).ravel(), 1e-12)) @ Fv
X = np.zeros((nv, NP))
for k in range(NP): X[:, k] = Fv @ (lab == k).astype(float)
for _ in range(ITER): X = Av @ X
Lv = X.argmax(1); L3 = Lv[f]
# cut positions use a smoother field (T_ITER passes) so boundaries follow smooth curves, while the vertex colours
# (topology) come from the light field above, which keeps thin features (eye-white crescents, lash lines)
T_ITER = int(os.environ.get('REFINE_T_ITER', '4'))
for _ in range(T_ITER): X = Av @ X
same = (L3[:, 0] == L3[:, 1]) & (L3[:, 1] == L3[:, 2])
own = (L3 == lab[:, None]).any(1)

# split points on every edge whose end vertices disagree (shared by both incident triangles)
a_, b_ = np.minimum(ev[:, 0], ev[:, 1]), np.maximum(ev[:, 0], ev[:, 1])
diff = Lv[a_] != Lv[b_]
keys = np.unique(a_[diff] * nv + b_[diff]); ka, kb = keys // nv, keys % nv
la, lb = Lv[ka], Lv[kb]
pa = X[ka, la] - X[ka, lb]; pb = X[kb, la] - X[kb, lb]          # >0 at a, <0 at b (a wins at a, b wins at b)
t = np.clip(pa / np.maximum(pa - pb, 1e-12), 0.05, 0.95)
P = v[ka] * (1 - t)[:, None] + v[kb] * t[:, None]
eidx = nv + np.arange(len(keys))
def epoint(u, w):
    k = np.minimum(u, w) * nv + np.maximum(u, w); return eidx[np.searchsorted(keys, k)]

newv = [v, P]; nextv = nv + len(keys)
F_out = [f[same]]; L_out = [lab[same]]
idx2 = np.nonzero(~same)[0]
# rotate every split triangle so that corner 0 is the 'odd' one (two-label case) - keeps orientation
f2 = f[idx2]; L2 = L3[idx2]
three = (L2[:, 0] != L2[:, 1]) & (L2[:, 1] != L2[:, 2]) & (L2[:, 0] != L2[:, 2])
two = ~three
# two-label triangles
t2 = np.nonzero(two)[0]; ff = f2[t2]; ll = L2[t2]
odd = np.where(ll[:, 1] == ll[:, 2], 0, np.where(ll[:, 0] == ll[:, 2], 1, 2))
rot = np.stack([odd, (odd + 1) % 3, (odd + 2) % 3], 1)
p, q, r = [ff[np.arange(len(ff)), rot[:, i]] for i in range(3)]
lp = Lv[p]; lq = Lv[q]
epq = epoint(p, q); epr = epoint(p, r)
keep = own[idx2[t2]]; fl = lab[idx2[t2]]
F_out += [np.stack([p, epq, epr], 1), np.stack([epq, q, r], 1), np.stack([epq, r, epr], 1)]
L_out += [np.where(keep, lp, fl), np.where(keep, lq, fl), np.where(keep, lq, fl)]
# three-label triangles: cut through the centroid
t3 = np.nonzero(three)[0]
if len(t3):
    ff = f2[t3]; p, q, r = ff[:, 0], ff[:, 1], ff[:, 2]
    m = nextv + np.arange(len(t3)); newv.append(v[ff].mean(1)); nextv += len(t3)
    epq, eqr, erp = epoint(p, q), epoint(q, r), epoint(r, p)
    keep = own[idx2[t3]]; fl = lab[idx2[t3]]
    for (c, e1, e2) in ((p, epq, erp), (q, eqr, epq), (r, erp, eqr)):
        lc = Lv[c]
        F_out += [np.stack([c, e1, m], 1), np.stack([c, m, e2], 1)]
        L_out += [np.where(keep, lc, fl), np.where(keep, lc, fl)]
V = np.concatenate(newv); F = np.concatenate(F_out); L = np.concatenate(L_out)
# drop zero-area slivers is not needed (t clipped to 0.05-0.95); report topology
rep = meshutil.topology_report(V, F)
print('refined: %d -> %d faces (%d split edges, %d three-colour triangles), ITER %d' % (n, len(F), len(keys), len(t3), ITER))
print(rep)
assert rep['is_watertight'] and rep['body_count'] == 1, 'refinement broke the mesh'
area0 = area.sum(); area1 = meshutil.face_areas(V, F).sum(); print('surface area %.1f -> %.1f mm2' % (area0, area1))
np.savez_compressed('bust_rf.npz', v=V, f=F.astype(np.int64)); np.save('labels_true_rf.npy', L.astype(np.int32))
