"""Family 70th, mom's right arm v2: relaxed at her side WITHOUT any cut (owner: v1 "hand looks twisted").

v1 cut the forearm off at the elbow, swung it and re-joined it: visible seams, and the palm still faced
forward, so the hanging hand read as twisted.  Gemini's family baby-hand lesson: keep a genuine sculpted
part and never show a joint.  v2 keeps mom's own arm in one piece:
  1. free the hand from the trousers: delete the thin contact strip on both sides, fill the trousers hole
     with a smooth patch fitted to the surrounding cloth, close the palm with a membrane (it ends up against
     her thigh);
  2. bend at the elbow with a smooth per-vertex rotation (angle ramps over 5 mm across the elbow, no seam);
  3. pronate the forearm gradually from elbow (0) to wrist (full) so the palm faces her thigh and the
     knuckles face outward, as a relaxed hanging hand does;
  4. checks: watertight, the moved arm keeps clear of her body, zero overlap with the other two parts.
"""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import meshops  # noqa: E402

D = Path(__file__).resolve().parents[1] / "models" / "check"
OUT = Path(__file__).resolve().parent
z = np.load(D / "mesh.npz")
V0, F0, C0 = z["v"].astype(np.float64), z["f"].astype(np.int64), z["rgb"].astype(np.float64)
fl = np.load(D / "face_body.npy")
u2, inv2 = np.unique(F0[fl == 2], return_inverse=True)
V, F, C = V0[u2], inv2.reshape(-1, 3), C0[u2]
cen = V[F].mean(1)
arm = np.load(OUT / "mom_arm_faces.npy")                 # skin component of her right arm below the armpit

E = np.array([53.9, 12.3, 64.6])                        # elbow centre
W = np.array([58.7, 15.1, 57.5])                        # wrist centre
A_F = (W - E) / np.linalg.norm(W - E)
L_F = np.linalg.norm(W - E)
KNUCKLE = np.array([0.0, 1.0, 0.0])                     # knuckles face back now (palm on her hip)
TARGET_DOWN = np.array([0.0, 0.12, -1.0]) / np.linalg.norm([0.0, 0.12, -1.0])
TARGET_KNUCKLE = np.array([-0.95, 0.3, 0.0]) / np.linalg.norm([-0.95, 0.3, 0.0])   # outward, a little back


def rot(axis, ang):
    axis = axis / np.linalg.norm(axis)
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- 1. free the hand from the trousers
low_arm = arm & (cen[:, 2] < 60.5)
other = ~arm
d_a, _ = cKDTree(cen[other]).query(cen[low_arm], distance_upper_bound=0.8)
d_o, _ = cKDTree(cen[low_arm]).query(cen[other], distance_upper_bound=0.8)
dele = np.zeros(len(F), bool)
dele[np.flatnonzero(low_arm)[np.isfinite(d_a)]] = True
dele[np.flatnonzero(other)[np.isfinite(d_o)]] = True
print(f"contact strip: {dele.sum()} faces ({(dele & arm).sum()} hand side, {(dele & ~arm).sum()} trousers side)")
keep = ~dele
fa, fb, _ = meshops.face_adjacency(F, len(V))
touch = keep[fa] & keep[fb] & (arm[fa] != arm[fb]) & (np.minimum(cen[fa, 2], cen[fb, 2]) < 60.5)
print("remaining hand-trouser adjacencies below z 60.5:", int(touch.sum()))
assert touch.sum() == 0, "hand still touches the trousers"

import pymeshlab as ml
Fk = F[keep]
uk = np.unique(Fk); mp = np.full(len(V), -1, np.int64); mp[uk] = np.arange(len(uk))
Vk, Fk, Ck = V[uk], mp[Fk], C[uk]
arm_v = np.zeros(len(V), bool); arm_v[np.unique(F[arm])] = True
arm_vk = arm_v[uk]
nk = len(Vk)
ms = ml.MeshSet()
ms.add_mesh(ml.Mesh(vertex_matrix=Vk, face_matrix=Fk))
ms.meshing_close_holes(maxholesize=8000, newfaceselected=True, selfintersection=False)
for _ in range(3):
    ms.meshing_surface_subdivision_midpoint(selected=True, threshold=ml.PercentageValue(0.3))
ms.apply_coord_laplacian_smoothing(stepsmoothnum=40, boundary=False, selected=True)
mm = ms.current_mesh()
V2, F2 = mm.vertex_matrix().copy(), mm.face_matrix().astype(np.int64)
V2[:nk] = Vk
seln = mm.face_selection_array().astype(bool)
newv = np.zeros(len(V2), bool); newv[np.unique(F2[seln])] = True; newv[:nk] = False
e2 = np.r_[F2[seln][:, [0, 1]], F2[seln][:, [1, 2]], F2[seln][:, [2, 0]]]
_, plab = connected_components(coo_matrix((np.ones(len(e2)), (e2[:, 0], e2[:, 1])), shape=(len(V2),) * 2),
                               directed=False)
tk = cKDTree(Vk)
arm2 = np.zeros(len(V2), bool); arm2[:nk] = arm_vk
trouser_patch_v = []
for pid in np.unique(plab[newv]):
    pv = np.flatnonzero((plab == pid) & newv)
    bnd = np.unique(F2[seln][np.isin(F2[seln], pv).any(1)].ravel())
    bnd = bnd[bnd < nk]
    on_arm = arm_vk[bnd].mean() if len(bnd) else 0
    if on_arm > 0.5:
        arm2[pv] = True                                  # palm membrane: moves with the arm
        print(f"  palm patch: {len(pv)} verts (membrane)")
        continue
    ring = np.unique(np.concatenate([np.asarray(r_, np.int64) for r_ in tk.query_ball_point(V2[pv], 2.0)]))
    ring = ring[~arm_vk[ring]]
    P = Vk[ring]; m0 = P.mean(0)
    _, _, vt = np.linalg.svd(P - m0, full_matrices=False)
    U_, W_, N_ = vt
    w = P - m0
    A = np.c_[np.ones(len(P)), w @ U_, w @ W_, (w @ U_) ** 2, (w @ U_) * (w @ W_), (w @ W_) ** 2]
    co, *_ = np.linalg.lstsq(A, w @ N_, rcond=None)
    wq = V2[pv] - m0; pu, pw = wq @ U_, wq @ W_
    V2[pv] = m0 + pu[:, None] * U_ + pw[:, None] * W_ + (np.c_[np.ones(len(pv)), pu, pw, pu * pu, pu * pw, pw * pw] @ co)[:, None] * N_
    # gentle umbrella smoothing of the patch interior (removes the odd spike where the fit extrapolates)
    pf = F2[np.isin(F2, pv).any(1)]
    ee = np.r_[pf[:, [0, 1]], pf[:, [1, 2]], pf[:, [2, 0]]]
    Adj = coo_matrix((np.ones(2 * len(ee)), (np.r_[ee[:, 0], ee[:, 1]], np.r_[ee[:, 1], ee[:, 0]])),
                     shape=(len(V2),) * 2).tocsr()
    Adj.data[:] = 1.0
    deg = np.asarray(Adj.sum(1)).ravel()
    for _ in range(12):
        avg = (Adj @ V2) / np.maximum(deg, 1)[:, None]
        V2[pv] = 0.5 * V2[pv] + 0.5 * avg[pv]
    trouser_patch_v.append(pv)
    print(f"  trousers patch: {len(pv)} verts, fit on {len(ring)} cloth verts")
_, near = tk.query(V2)
C2 = Ck[near]
cloth = np.flatnonzero(~arm_vk)                          # trousers patch takes CLOTH colour only
tc = cKDTree(Vk[cloth])
for pv in trouser_patch_v:
    _, nn = tc.query(V2[pv])
    C2[pv] = Ck[cloth[nn]]
print("open edges after fill:", meshops.open_edge_count(F2, len(V2)))
# drop loose fragments (a tiny closed shell was left at the old contact, rendered as a dark speck)
ga, gb, _ = meshops.face_adjacency(F2, len(V2))
ncomp, clab = connected_components(coo_matrix((np.ones(len(ga)), (ga, gb)), shape=(len(F2),) * 2), directed=False)
sizes = np.bincount(clab)
small = sizes[clab] < 5000
if small.any():
    print(f"  dropping {small.sum()} faces in {int((sizes < 5000).sum())} loose fragment(s)")
    F2 = F2[~small]
    seln = seln[~small]
    usedv = np.unique(F2)
    remap = np.full(len(V2), -1, np.int64); remap[usedv] = np.arange(len(usedv))
    F2 = remap[F2]; V2 = V2[usedv]; C2 = C2[usedv]; arm2 = arm2[usedv]

# ---------------------------------------------------------------- 2+3. bend + pronate, no cut
B_AX = np.cross(A_F, TARGET_DOWN); THETA = np.arctan2(np.linalg.norm(B_AX), A_F @ TARGET_DOWN)
Rb = rot(B_AX, THETA)
k0 = KNUCKLE - (KNUCKLE @ A_F) * A_F; k0 /= np.linalg.norm(k0)
best = None
for phi in np.radians(np.arange(-180, 181, 1.0)):
    kk = Rb @ (rot(A_F, phi) @ k0)
    sc = kk @ TARGET_KNUCKLE
    if best is None or sc > best[0]:
        best = (sc, phi)
PHI = best[1]
print(f"bend {np.degrees(THETA):.1f} deg, pronation {np.degrees(PHI):.0f} deg (knuckle match {best[0]:.2f})")

P = V2.copy()
mv = np.flatnonzero(arm2)
p = P[mv] - E
t = (p @ A_F) / L_F
wt = smoothstep(0.05, 1.0, t)                          # twist ramps from elbow to wrist
wb = smoothstep(2.5, -2.5, P[mv, 2] - E[2])            # bend ramps across the elbow (5 mm)
out = np.empty_like(p)
for i in range(len(mv)):
    q = p[i]
    if wt[i] > 0:
        q = rot(A_F, PHI * wt[i]) @ q
    if wb[i] > 0:
        q = rot(B_AX, THETA * wb[i]) @ q
    out[i] = q
P[mv] = out + E
moved = np.linalg.norm(P - V2, axis=1) > 1e-6
print(f"moved {moved.sum()} vertices")

# clearance of the moved arm from the rest of her body
still = ~arm2
dmin, _ = cKDTree(P[still]).query(P[mv][P[mv, 2] < 62])
print(f"moved forearm/hand: min distance to her body {dmin.min():.2f} mm, below 0.3 mm: {(dmin < 0.3).sum()} verts")

import manifold3d as m3
M = m3.Manifold(m3.Mesh(vert_properties=np.hstack([P, C2 / 255.0]).astype(np.float32), tri_verts=F2.astype(np.uint32)))
print("mom+boy", M.status(), f"{M.volume():.0f} mm3, genus {M.genus()}")
for b, nm in ((0, "grandpa"), (1, "grandma+dad+girl")):
    ub, ib = np.unique(F0[fl == b], return_inverse=True)
    Mo = m3.Manifold(m3.Mesh(vert_properties=V0[ub].astype(np.float32), tri_verts=ib.reshape(-1, 3).astype(np.uint32)))
    print(f"overlap with {nm}: {(M ^ Mo).volume():.3f} mm3")

parts = [(P, F2, C2, 2)]
for b in (0, 1):
    ub, ib = np.unique(F0[fl == b], return_inverse=True)
    parts.append((V0[ub], ib.reshape(-1, 3), C0[ub], b))
AV, AF, AC, FB, off = [], [], [], [], 0
for pv_, pf, pc, b in parts:
    AV.append(pv_); AF.append(pf + off); AC.append(pc); FB.append(np.full(len(pf), b)); off += len(pv_)
AV, AF, AC = np.vstack(AV), np.vstack(AF), np.vstack(AC)
np.savez(OUT / "mesh_mom_v2.npz", v=AV, f=AF.astype(np.int32), rgb=AC.astype(np.uint8))
np.save(OUT / "face_body_mom_v2.npy", np.concatenate(FB).astype(np.int8))
print("open edges", meshops.open_edge_count(AF, len(AV)), "faces", len(AF))
