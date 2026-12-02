"""Family 70th: mom's right forearm -> hanging relaxed at her side (owner 2026-12-01: "just change women arm").

Tripo bent mom's hidden right forearm inward at the elbow, so her hand rests on the back of her own hip
(reads as a fist behind the boy).  Dad's arm stays as it is (owner).
Plan: select the forearm + hand beyond the elbow; if it touches nothing but the elbow, rotate it about the
elbow (skinning weights blend over the elbow) so it hangs straight down at her side -- no cutting, no holes.
stage 'select': render the selection and report its boundary loops (1 loop = free arm, >1 = fused contact).
"""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import meshops  # noqa: E402
import glb_check as g  # noqa: E402

D = Path(__file__).resolve().parents[1] / "models" / "check"
OUT = Path(__file__).resolve().parent
STAGE = sys.argv[1] if len(sys.argv) > 1 else "select"

z = np.load(D / "mesh.npz")
V0, F0, C0 = z["v"].astype(np.float64), z["f"].astype(np.int64), z["rgb"].astype(np.float64)
fl = np.load(D / "face_body.npy")
u2, inv2 = np.unique(F0[fl == 2], return_inverse=True)
V, F, C = V0[u2], inv2.reshape(-1, 3), C0[u2]           # body 2 = mom + boy
fn, area = meshops.face_normals_areas(V, F)
cen = V[F].mean(1)

E = np.array([49.5, 11.5, 65.0])                        # elbow
AX = np.array([E, [53.0, 12.3, 61.0], [56.5, 13.0, 57.5], [59.5, 13.5, 53.5], [61.5, 13.2, 49.5]])
RAD = np.array([3.4, 3.2, 3.0, 3.8, 3.4])


def axis_frac(p):
    best = np.full(len(p), np.inf); q = np.zeros_like(p); r = np.zeros(len(p))
    for i in range(len(AX) - 1):
        a, b = AX[i], AX[i + 1]; ab = b - a
        t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
        qq = a + t[:, None] * ab; d = np.linalg.norm(p - qq, axis=1)
        rr = RAD[i] + t * (RAD[i + 1] - RAD[i])
        m = d / rr < best
        best[m] = (d / rr)[m]; q[m] = qq[m]; r[m] = rr[m]
    return best, q


frac, q = axis_frac(cen)
rad = (cen - q) / np.maximum(np.linalg.norm(cen - q, axis=1, keepdims=True), 1e-9)
outward = np.einsum("ij,ij->i", fn, rad)
below_elbow = ((cen - E) @ (AX[1] - E)) > -0.5
sel = (frac < 1.0) & (outward > 0.0) & below_elbow
fa, fb, ev = meshops.face_adjacency(F, len(V))
both = sel[fa] & sel[fb]
n, lab = connected_components(coo_matrix((np.ones(both.sum()), (fa[both], fb[both])), shape=(len(F),) * 2),
                              directed=False)
big = np.bincount(lab[sel], weights=area[sel]).argmax()
sel &= lab == big
for _ in range(3):
    nb = np.zeros(len(F)); np.add.at(nb, fa, sel[fb]); np.add.at(nb, fb, sel[fa])
    sel |= nb >= 2
# boundary of the selection: edges between selected and unselected faces -> loops
cut = sel[fa] != sel[fb]
be = ev[cut]
gv = coo_matrix((np.ones(len(be)), (be[:, 0], be[:, 1])), shape=(len(V),) * 2)
nl, ll = connected_components(gv, directed=False)
used = np.unique(be)
loops = np.unique(ll[used])
print(f"selected {sel.sum()} faces, {area[sel].sum():.1f} mm2; boundary loops: {len(loops)}")
for L in loops:
    vv = used[ll[used] == L]
    print(f"  loop: {len(vv)} verts, centre {np.round(V[vv].mean(0), 1)}, z {V[vv,2].min():.1f}..{V[vv,2].max():.1f}")

if STAGE == "select":
    Cs = C.copy(); Cs[np.unique(F[sel])] = [255, 0, 160]
    box = (np.array([35.0, -25, 40]), np.array([75.0, 30, 85]))
    ims = g.render(V, F, Cs, [180, 270, 225, 135], size=700, clay=False, box=box)
    g.strip(ims, ["back", "side from -x", "back-right 3/4", "back-left 3/4"], OUT / "mom_select.png")
    sys.exit()

# =================================================================== build (forearm by skin colour)
import pymeshlab as ml
import manifold3d as m3
from scipy.spatial import cKDTree

fore = np.load(OUT / "mom_fore_faces.npy")             # skin component of the arm below the elbow (z < 64.5)
E = np.array([53.6, 11.8, 64.6])                        # elbow centre (arm centre line at z 64-65)
HAND = np.array([61.0, 13.8, 50.5])                     # hand centre now


def fill_and_fair(Vk, Fk, Ck, label, project_below=None):
    """pymeshlab close holes, refine, fair new vertices, project onto a local quadratic of the ring."""
    ms = ml.MeshSet()
    ms.add_mesh(ml.Mesh(vertex_matrix=Vk, face_matrix=Fk))
    nk = len(Vk)
    ms.meshing_close_holes(maxholesize=6000, newfaceselected=True, selfintersection=False)
    for _ in range(3):
        ms.meshing_surface_subdivision_midpoint(selected=True, threshold=ml.PercentageValue(0.3))
    ms.apply_coord_laplacian_smoothing(stepsmoothnum=40, boundary=False, selected=True)
    mm = ms.current_mesh()
    V2, F2 = mm.vertex_matrix().copy(), mm.face_matrix().astype(np.int64)
    V2[:nk] = Vk                                         # original vertices never move
    seln = mm.face_selection_array().astype(bool)
    newv = np.zeros(len(V2), bool); newv[np.unique(F2[seln])] = True; newv[:nk] = False
    e2 = np.r_[F2[seln][:, [0, 1]], F2[seln][:, [1, 2]], F2[seln][:, [2, 0]]]
    npch, plab = connected_components(coo_matrix((np.ones(len(e2)), (e2[:, 0], e2[:, 1])),
                                                 shape=(len(V2),) * 2), directed=False)
    tk = cKDTree(Vk)
    for pid in np.unique(plab[newv]):
        pv = np.flatnonzero((plab == pid) & newv)
        if len(pv) < 3:
            continue
        if project_below is None or V2[pv, 2].mean() > project_below:
            continue                                     # membrane only (elbow caps, palm): no quadratic fit
        ring = np.unique(np.concatenate([np.asarray(r_, np.int64) for r_ in tk.query_ball_point(V2[pv], 2.0)]))
        if len(ring) < 12:
            continue
        P = Vk[ring]; m0 = P.mean(0)
        _, _, vt = np.linalg.svd(P - m0, full_matrices=False)
        U_, W_, N_ = vt
        w = P - m0
        A = np.c_[np.ones(len(P)), w @ U_, w @ W_, (w @ U_) ** 2, (w @ U_) * (w @ W_), (w @ W_) ** 2]
        co, *_ = np.linalg.lstsq(A, w @ N_, rcond=None)
        wq = V2[pv] - m0; pu, pw = wq @ U_, wq @ W_
        pn = np.c_[np.ones(len(pv)), pu, pw, pu * pu, pu * pw, pw * pw] @ co
        V2[pv] = m0 + pu[:, None] * U_ + pw[:, None] * W_ + pn[:, None] * N_
    _, near = tk.query(V2)
    print(f"  {label}: {seln.sum()} new faces, open edges {meshops.open_edge_count(F2, len(V2))}")
    return V2, F2, Ck[near]


def compact(mask):
    Fs = F[mask]; uu = np.unique(Fs); mp = np.full(len(V), -1, np.int64); mp[uu] = np.arange(len(uu))
    return V[uu], mp[Fs], C[uu]


def to_m(Vx, Fx, Cx):
    return m3.Manifold(m3.Mesh(vert_properties=np.hstack([Vx, Cx / 255.0]).astype(np.float32),
                               tri_verts=Fx.astype(np.uint32)))


# 1. body without the forearm, holes filled smoothly (trousers contact + elbow cap).
#    Also drop body faces within 0.9 mm of the forearm: the crevice and leftover skin slivers at the
#    old hand contact made folds and a pink smudge in the first fill.
fore_v = np.unique(F[fore])
dnear, _ = cKDTree(V[fore_v]).query(cen, distance_upper_bound=0.9)
dele = fore | (np.isfinite(dnear) & (cen[:, 2] < 63.5))
print(f"deleting {fore.sum()} forearm faces + {(dele & ~fore).sum()} contact-margin faces")
Vb, Fb, Cb = compact(~dele)
Vb, Fb, Cb = fill_and_fair(Vb, Fb, Cb, "body", project_below=62.0)
body = to_m(Vb, Fb, Cb)
print("body", body.status(), f"{body.volume():.0f} mm3")

# 2. the forearm as a closed solid (elbow ring + palm contact patch closed)
Vf, Ff, Cf = compact(fore)
Vf, Ff, Cf = fill_and_fair(Vf, Ff, Cf, "forearm")
fa_m = to_m(Vf, Ff, Cf)
if fa_m.status() != m3.Error.NoError or fa_m.volume() <= 0:
    fa_m = to_m(Vf, Ff[:, ::-1].copy(), Cf)
print("forearm", fa_m.status(), f"{fa_m.volume():.0f} mm3")

# 3. rotate about the elbow so elbow->hand points straight down (a little back, like a relaxed arm)
d = HAND - E; d /= np.linalg.norm(d)
target = np.array([0.0, 0.12, -1.0]); target /= np.linalg.norm(target)
ax_ = np.cross(d, target); s = np.linalg.norm(ax_); c = d @ target; ax_ /= s
K = np.array([[0, -ax_[2], ax_[1]], [ax_[2], 0, -ax_[0]], [-ax_[1], ax_[0], 0]])
R = np.eye(3) + s * K + (1 - c) * K @ K
print(f"rotation {np.degrees(np.arctan2(s, c)):.1f} deg about {np.round(ax_, 2)}")
M34 = np.hstack([R, (E - R @ E)[:, None]])
fa_r = fa_m.transform(M34.tolist())
# exact elbow: flat planar cuts inside the arm's own outline, joined by the convex hull of the two outlines
skin_rgb = (C[F[fore]].reshape(-1, 3).mean(0) / 255).tolist()
Z_UP, Z_FA = 66.0, 63.5


def arm_polygon(Mf, zc, near):
    best = None
    for P in Mf.slice(zc).to_polygons():
        P = np.asarray(P)
        if len(P) < 3:
            continue
        x, y = P[:, 0], P[:, 1]
        area_ = 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)
        d = np.hypot(*(P.mean(0) - near[:2]))
        if abs(area_) > 5 and (best is None or d < best[0]):
            best = (d, P, abs(area_))
    return best[1], best[2]


poly_up, a_up = arm_polygon(body, Z_UP, E)
cs = m3.CrossSection([poly_up.tolist()]).offset(0.4, m3.JoinType.Round)
stump = m3.Manifold.extrude(cs, Z_UP - 62.5).translate([0, 0, 62.5])
body_t = body - stump                                     # flat cap exactly at z 66 inside the arm outline
fa_t = fa_m.trim_by_plane([0.0, 0.0, -1.0], -Z_FA)        # keep z <= 63.5: forearm with a flat top
poly_fa, a_fa = arm_polygon(fa_t, Z_FA - 1e-3, E + (HAND - E) * 0.1)
fa_r = fa_t.transform(M34.tolist())
top_up = np.c_[poly_up, np.full(len(poly_up), Z_UP)]
top_fa = np.c_[poly_fa, np.full(len(poly_fa), Z_FA)]
top_fa = (R @ (top_fa - E).T).T + E
joint = m3.Manifold.hull_points(np.vstack([top_up, top_fa]).astype(np.float32)).refine_to_length(0.25).set_properties(3, lambda p_, pr: skin_rgb)
print(f"stump outline {a_up:.1f} mm2, forearm outline {a_fa:.1f} mm2, joint {joint.volume():.1f} mm3")
body = body_t
new2 = body + fa_r + joint
print("new body2", new2.status(), f"{new2.volume():.0f} mm3 (was {to_m(V, F, C).volume():.0f}), genus {new2.genus()}")
for b, nm in ((0, "grandpa"), (1, "grandma+dad+girl")):
    ub, ib = np.unique(F0[fl == b], return_inverse=True)
    Mo = m3.Manifold(m3.Mesh(vert_properties=V0[ub].astype(np.float32), tri_verts=ib.reshape(-1, 3).astype(np.uint32)))
    print(f"overlap with {nm}: {(new2 ^ Mo).volume():.3f} mm3")

mesh = new2.to_mesh()
P = np.asarray(mesh.vert_properties, np.float64); T = np.asarray(mesh.tri_verts, np.int64)
mf, mt = np.asarray(mesh.merge_from_vert, np.int64), np.asarray(mesh.merge_to_vert, np.int64)
rm = np.arange(len(P)); rm[mf] = mt; T = rm[T]
us = np.unique(T); iv = np.full(len(P), -1); iv[us] = np.arange(len(us))
parts = [(P[us, :3], iv[T], np.clip(P[us, 3:6] * 255, 0, 255), 2)]
for b in (0, 1):
    ub, ib = np.unique(F0[fl == b], return_inverse=True)
    parts.append((V0[ub], ib.reshape(-1, 3), C0[ub], b))
AV, AF, AC, FB, off = [], [], [], [], 0
for pv, pf, pc, b in parts:
    AV.append(pv); AF.append(pf + off); AC.append(pc); FB.append(np.full(len(pf), b)); off += len(pv)
AV, AF, AC = np.vstack(AV), np.vstack(AF), np.vstack(AC)
np.savez(OUT / "mesh_mom.npz", v=AV, f=AF.astype(np.int32), rgb=AC.astype(np.uint8))
np.save(OUT / "face_body_mom.npy", np.concatenate(FB).astype(np.int8))
print("open edges", meshops.open_edge_count(AF, len(AV)), "faces", len(AF))
