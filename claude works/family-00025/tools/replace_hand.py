"""Replace a baby hand with the 5-digit hand from baby_hand.py (owner 2026-11-28). The old hand (skin faces past the
wrist, t > TCUT along the arm axis) is removed with its convex hull (dilated DIL mm, checked to contain no other
surface), the new hand is unioned on (manifold3d), the face labels are carried by face_id (body faces keep theirs,
new hand faces are skin), and the wrist seam is faired. env IN OUT; hand placement W f n SIDE ARM (unit, wrist->elbow is
-ARM) C (arm axis point) TCUT RAD SCALE CURL."""
import os, sys, numpy as np, trimesh, manifold3d as mf
from scipy.spatial import ConvexHull, Delaunay
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve
sys.path.insert(0, os.path.dirname(__file__)); from baby_hand import hand_mesh
E = os.environ.get; vec = lambda k: np.array(list(map(float, E(k).split(','))))
z = np.load(E('IN')); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
C, ax, W, f, n = vec('C'), vec('ARM'), vec('W'), vec('F'), vec('N'); ax /= np.linalg.norm(ax)
TCUT, RAD = float(E('TCUT', '3')), float(E('RAD', '14'))
c = V[F].mean(1); t = (c - C) @ ax; rr = np.linalg.norm((c - C) - np.outer(t, ax), axis=1)
old = (L == 0) & (t > TCUT) & (t < float(E('TMAX', '24'))) & (rr < RAD) & (c[:, 0] > float(E('XMIN', '-1e9')))
if E('OLDBOX'):
    b = vec('OLDBOX'); old &= (c[:, 0] > b[0]) & (c[:, 0] < b[1]) & (c[:, 1] > b[2]) & (c[:, 1] < b[3]) & (c[:, 2] > b[4]) & (c[:, 2] < b[5])
NOCUT = E('NOCUT') == '1'
if NOCUT: old[:] = False; old[0] = True     # nothing to remove (no hand there, e.g. a forearm that ends in the body)
hv = np.unique(F[old]); P = V[hv]; cen = P.mean(0); DIL = float(E('DIL', '0.25'))
Pd = cen + (P - cen) * (1 + DIL / np.maximum(np.linalg.norm(P - cen, axis=1, keepdims=True), 1e-6))
hull = ConvexHull(Pd) if not NOCUT else None; other = np.setdiff1d(np.arange(len(V)), hv)
near = other[np.linalg.norm(V[other] - cen, axis=1) < 30]; ins = (Delaunay(Pd[hull.vertices]).find_simplex(V[near]) >= 0) if not NOCUT else np.zeros(len(near), bool)
# vertices of the arm just below the cut plane are allowed inside (they get cut); anything else is an error
tv = (V[near] - C) @ ax; bad = ins & (tv < TCUT - 1.5)
print('old hand: %d faces, hull contains %d other vertices (%d well below the cut)' % (old.sum(), ins.sum(), bad.sum()))
assert bad.sum() <= int(E('ALLOWBAD', '0')), 'hull would cut another surface'
HV, HF = hand_mesh(W, f, n, E('SIDE', 'R'), float(E('SCALE', '1')), float(E('CURL', '12')), vox=float(E('VOX', '0.06')), arm=ax,
                   wlen=float(E('WLEN', '5.5')), wrad=float(E('WRAD', '3.2')),
                   wellip=None if not E('WELLIP') else (vec('WELLIP')[:3],) + tuple(vec('WELLIP')[3:]))
hm = trimesh.Trimesh(HV, HF, process=False); print('new hand: %d faces, watertight %s, volume %.1f mm3' % (len(HF), hm.is_watertight, hm.volume))
n0 = len(F)
def M(v, f_, fid): return mf.Manifold(mf.Mesh(vert_properties=np.ascontiguousarray(v, np.float32), tri_verts=np.ascontiguousarray(f_, np.uint32), face_id=np.ascontiguousarray(fid, np.uint32)))
body = M(V, F, np.arange(n0)); print('body status', body.status())

# keep only the part of the hull beyond the wrist plane
big = 200.0; half = mf.Manifold.cube([big, big, big], True).translate([0, 0, big / 2])
zax = np.array([0, 0, 1.0]); v_ = np.cross(zax, ax); s_ = np.linalg.norm(v_); c_ = zax @ ax
K = np.array([[0, -v_[2], v_[1]], [v_[2], 0, -v_[0]], [-v_[1], v_[0], 0]]); Rm = np.eye(3) + K + K @ K * ((1 - c_) / (s_ ** 2 + 1e-12))
T4 = np.c_[Rm, C + ax * TCUT]; half = half.transform(T4.astype(np.float32).tolist() if False else T4)
hand = M(HV, HF, n0 + np.arange(len(HF)))
res = body + hand if NOCUT else (body - (mf.Manifold.hull_points(np.ascontiguousarray(hull.points[hull.vertices], np.float32)) ^ half)) + hand
print('result status', res.status(), 'genus', res.genus())
out = res.to_mesh(); V2 = np.asarray(out.vert_properties, float)[:, :3]; F2 = np.asarray(out.tri_verts, np.int64); fid = np.asarray(out.face_id, np.int64)
L2 = np.where(fid < n0, L[np.minimum(fid, n0 - 1)], 0)
# fair the wrist seam: vertices within SEAM mm of the cut plane ring, skin only
c2 = V2[F2].mean(1); t2 = (c2 - C) @ ax; r2 = np.linalg.norm((c2 - C) - np.outer(t2, ax), axis=1)
SEAM = float(E('SEAM', '2.0'))
reg = (L2 == 0) & (t2 > TCUT - SEAM) & (t2 < TCUT + float(E('SEAMUP', '1.5'))) & (r2 < 7.5)
nv = len(V2); free = np.setdiff1d(np.unique(F2[reg]), np.unique(F2[~reg]))
m2 = trimesh.Trimesh(V2, F2, process=False); e = m2.edges_unique
Wm = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr()
Lp = (diags(np.asarray(Wm.sum(1)).ravel()) - Wm).tocsr(); L2m = (Lp @ Lp).tocsr()
fixed = np.setdiff1d(np.arange(nv), free)
if len(free) and float(E('SEAM', '2.0')) > 0:
    A = L2m[free][:, free].tocsc(); B = L2m[free][:, fixed]
    for k in range(3): V2[free, k] = spsolve(A, -(B @ V2[fixed, k]))
m3 = trimesh.Trimesh(V2, F2, process=False)
Ec = np.sort(np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]], 1); _, cnt = np.unique(Ec, axis=0, return_counts=True)
nu = len(np.unique(np.round(V2, 6), axis=0))
print('faces %d -> %d | seam faired %d verts | edges not shared by 2: %d | coincident at 6 dp: %d | watertight %s bodies %d | volume %.1f' % (
    n0, len(F2), len(free), (cnt != 2).sum(), nv - nu, m3.is_watertight, m3.body_count, m3.volume))
np.savez(E('OUT'), v=V2, f=F2.astype(np.int32), l=L2.astype('u1'))
