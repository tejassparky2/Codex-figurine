"""white_tee_jeans round 2 (owner circles 2026-12-04: "Few edges not colored it will be visible skin from upside
downside"): the brows and the moustache are raised pads; their walls (and the brows' inner tips) kept the texture's
skin colour, and the front-camera design only repaints front-facing faces. Grow black (label 1) from the pads onto
skin faces in the brow / moustache windows, crossing only convex or near-flat edges (never the concave crease where
a pad meets the face) and only onto wall faces (normal y > -WALL_NY: facing sideways, up or down, not the front), at most RINGS
face rings. Runs AFTER design_fig.py on pre.npy (the design's front vote painted the brow pad tips skin
where the texture brow ends short of the pad): grow_features.py [in.npy out.npy], default pre.npy in place."""
import numpy as np, trimesh
from scipy.sparse import coo_matrix, diags
WALL_NY, DOWN_NZ, RINGS, CREASE_DEG, SMOOTH_IT = 0.6, 0.15, 10, 30.0, 60
z = np.load('printable.npz'); V, F = z['v'], z['f']; m = trimesh.Trimesh(V, F, process=False)
import sys; SRC, DST = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ('pre.npy', 'pre.npy')
lab = np.load(SRC).astype(int); c = m.triangles_center; x, y, zz = c.T; area = m.area_faces
win = (((np.abs(x) > 1.0) & (np.abs(x) < 13.5) & (zz > 90.5) & (zz < 97.0)) |        # brows
       ((x > -10) & (x < 10) & (zz > 76.5) & (zz < 84.0))) & (y < 0)                  # moustache
# local relief: vertex offset from a lightly smoothed copy (window + margin), along the vertex normal
vb = np.zeros(len(V), bool); vb[F[win].ravel()] = True
grow_v = vb.copy()
for _ in range(8): grow_v[F[grow_v[F].any(1)].ravel()] = True
fsel = grow_v[F].all(1); Fs = F[fsel]; used = np.unique(Fs); idx = -np.ones(len(V), int); idx[used] = np.arange(len(used))
Fl = idx[Fs]; Vs = V[used]; n = len(Vs)
e = np.r_[Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]]
A = coo_matrix((np.ones(2*len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); A.data[:] = 1
Wm = diags(1/np.asarray(A.sum(1)).ravel()) @ A; S = Vs.copy()
for _ in range(SMOOTH_IT): S = 0.5*S + 0.5*(Wm @ S)
Nv = m.vertex_normals[used]; r = ((Vs - S)*Nv).sum(1)
rel_v = np.full(len(V), -9.0); rel_v[used] = r; rel_f = rel_v[F].mean(1)
ei, ej = m.face_adjacency.T; ang = np.degrees(m.face_adjacency_angles); cvx = m.face_adjacency_convex
passable = cvx | (ang < CREASE_DEG)                      # never across the concave crease where a pad meets the face
nrm = m.face_normals
mous = (zz < 85)
corner = (np.abs(x) > 3.0) & (np.abs(x) < 7.5)            # the owner circle: the underside wedge where the moustache turns down
cand = win & (lab == 0) & (nrm[:, 1] > -WALL_NY) & ~mous   # brow walls: not facing the front (the flat face skin faces -y)
cand |= win & mous & corner & (lab == 0) & (nrm[:, 2] < -DOWN_NZ)   # moustache: only its UNDERSIDE (faces down); the upper lip's
                                                            # top faces up (round 2 try 1 spilled ragged black onto it)
new = lab.copy(); total = np.zeros(len(F), bool)
for ring in range(RINGS):
    blk = new == 1
    hit = np.zeros(len(F), bool)
    cr = cand & ~(mous & (np.abs(x) < 3.0 + 1.0*(ring + 1)/RINGS*1.6))   # corner zone tapers in: no step at its inner edge
    k = passable & blk[ei] & cr[ej] & (new[ej] == 0); hit[ej[k]] = True
    k = passable & blk[ej] & cr[ei] & (new[ei] == 0); hit[ei[k]] = True
    if not hit.any(): break
    new[hit] = 1; total |= hit
# round 2b: hair-strand ends under the brow pads' inner tips (down-facing, behind a crease): up to TIP_RINGS rings
# across any edge, only down-facing skin in the tip zones (fixtures r2-brow-R/L-tip)
TIP_RINGS = 3
tipz = win & (zz > 90.5) & (np.abs(x) > 1.0) & (np.abs(x) < 4.2) & (nrm[:, 2] < -0.1)
for ring2 in range(TIP_RINGS):
    blk = new == 1; hit = np.zeros(len(F), bool)
    k = blk[ei] & tipz[ej] & (new[ej] == 0); hit[ej[k]] = True
    k = blk[ej] & tipz[ei] & (new[ei] == 0); hit[ei[k]] = True
    new[hit] = 1; total |= hit
print('brow tips: %.2f mm2 strand ends -> black' % area[total & tipz].sum())
np.save(DST, new.astype('u1'))
for nm, w in [('brow R', x < 0), ('brow L', x > 0)]:
    s = total & w & (zz > 90); print('%s: %.2f mm2 skin -> black' % (nm, area[s].sum()))
s = total & (zz < 85); print('moustache: %.2f mm2 skin -> black; rings %d' % (area[s].sum(), ring + 1))
# keep the grown walls through decal_refine: it repaints faces the front camera sees inside its windows from
# r2/face_cls.npy (the moustache underside is seen from the front above the teeth), so mark them black there too.
ids = np.load('r2/face_id.npy'); fc = np.load('r2/face_cls.npy')
hitpx = (ids >= 0) & total[np.clip(ids, 0, None)]
fc[hitpx] = 1; np.save('r2/face_cls.npy', fc); print('face_cls: %d pixels of grown walls -> black' % hitpx.sum())
