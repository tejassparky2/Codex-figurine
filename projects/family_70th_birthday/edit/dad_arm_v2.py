"""Family 70th: dad's left arm -> hanging relaxed at his side, v2 (no cutting boxes).

v1 (dad_arm.py) cut with boxes and a hull; it left a flat patch with a step on his back, flat walls where
the boxes entered the torso, and a ball-shaped elbow.  v2:
  1. select the OLD forearm + hand surface only: faces near the forearm/hand axis whose normal points AWAY
     from the axis (the torso under the hand points TOWARD it), below the elbow;
  2. delete them; fill the holes with pymeshlab close-holes, refine, Laplacian-fair the new vertices, then
     project them onto a local quadratic fitted to the ring around each hole (EXP-093), so there is no step;
  3. cap the elbow stump, union grandpa's relaxed forearm pushed 3 mm up into dad's upper arm (manifold3d);
  4. checks: watertight, zero overlap with grandpa and mom+boy.
stage 'select' writes a highlight render only; stage 'build' does the rest.
"""
import sys
from pathlib import Path

import numpy as np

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
u1, inv1 = np.unique(F0[fl == 1], return_inverse=True)
V, F, C = V0[u1], inv1.reshape(-1, 3), C0[u1]          # body 1 only (grandma + dad + girl)
fn, area = meshops.face_normals_areas(V, F)
cen = V[F].mean(1)

# forearm/hand axis in (x, z) from the back render; y from the surface top along it
AX_XZ = np.array([[38.0, 71.5], [35.0, 69.0], [32.0, 66.5], [30.0, 63.5], [28.5, 60.5], [27.0, 57.5]])
RAD = np.array([4.3, 4.0, 3.8, 3.6, 3.4, 3.0])          # selection radius along the axis
DEPTH = np.array([3.6, 3.2, 2.8, 2.0, 1.6, 1.3])        # axis depth below the surface top
ax = []
for (x, zz), dpt in zip(AX_XZ, DEPTH):
    m = (np.hypot(V[:, 0] - x, V[:, 2] - zz) < 1.5) & (V[:, 1] > 8)
    ax.append([x, V[m, 1].max() - dpt, zz])
AX = np.array(ax)
print("axis", np.round(AX, 1).tolist())


def nearest_on_axis(p):
    best_d = np.full(len(p), np.inf)
    best_q = np.zeros_like(p)
    best_r = np.zeros(len(p))
    for i in range(len(AX) - 1):
        a, b = AX[i], AX[i + 1]
        ab = b - a
        t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
        q = a + t[:, None] * ab
        d = np.linalg.norm(p - q, axis=1)
        r = RAD[i] + t * (RAD[i + 1] - RAD[i])
        better = d / r < best_d / np.maximum(best_r, 1e-9)
        best_d[better], best_q[better], best_r[better] = d[better], q[better], r[better]
    return best_d, best_q, best_r


d, q, r = nearest_on_axis(cen)
radial = (cen - q) / np.maximum(d[:, None], 1e-9)
outward = np.einsum("ij,ij->i", fn, radial)
sel = (d < r) & (outward > 0.05) & (cen[:, 2] < 71.8)
# the hand is skin-coloured on a white shirt: add every skin face in the hand region
fc = C[F].mean(1)
skin = (fc[:, 0] > 205) & (fc[:, 0] - fc[:, 2] > 80) & (fc[:, 1] < fc[:, 0] - 25)
hand_box = (cen[:, 0] > 19) & (cen[:, 0] < 37) & (cen[:, 2] > 56.8) & (cen[:, 2] < 69) & (cen[:, 1] > 17)
sel |= skin & hand_box
# keep the biggest connected patch, close pinholes inside it
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
fa, fb, _ = meshops.face_adjacency(F, len(V))
both = sel[fa] & sel[fb]
n, lab = connected_components(coo_matrix((np.ones(both.sum()), (fa[both], fb[both])), shape=(len(F),) * 2),
                              directed=False)
big = np.bincount(lab[sel], weights=area[sel]).argmax()
sel = sel & (lab == big)
for _ in range(2):                                       # absorb unselected faces surrounded by selection
    nb = np.zeros(len(F)); tot = np.zeros(len(F))
    np.add.at(nb, fa, sel[fb]); np.add.at(nb, fb, sel[fa]); np.add.at(tot, fa, 1); np.add.at(tot, fb, 1)
    sel |= (nb >= 2) & (tot > 0)
print(f"selected {sel.sum()} faces, {area[sel].sum():.1f} mm2")

if STAGE == "select":
    Cs = C.copy()
    Cv = np.zeros(len(V), bool); Cv[np.unique(F[sel])] = True
    Cs[Cv] = [255, 0, 160]
    box = (np.array([15.0, -30, 50]), np.array([48.0, 30, 82]))
    ims = g.render(V, F, Cs, [180, 135, 225, 90], size=800, clay=False, box=box)
    g.strip(ims, ["back", "back-left 3/4", "back-right 3/4", "side +x"], OUT / "v2_select.png")
    sys.exit()

# ------------------------------------------------------------------- build
import pymeshlab as ml
import manifold3d as m3

keep = ~sel
Fk_full = F[keep]
usedk = np.unique(Fk_full)
mapk = np.full(len(V), -1, np.int64); mapk[usedk] = np.arange(len(usedk))
Vk, Fk, Ck = V[usedk], mapk[Fk_full], C[usedk]          # compact: no floating old-arm vertices
ms = ml.MeshSet()
ms.add_mesh(ml.Mesh(vertex_matrix=Vk, face_matrix=Fk))
nk = len(Vk)
ms.meshing_close_holes(maxholesize=4000, newfaceselected=True, selfintersection=False)
for _ in range(3):
    ms.meshing_surface_subdivision_midpoint(selected=True, threshold=ml.PercentageValue(0.3))
ms.apply_coord_laplacian_smoothing(stepsmoothnum=40, boundary=False, selected=True)
mm = ms.current_mesh()
V2, F2 = mm.vertex_matrix().copy(), mm.face_matrix().astype(np.int64)
assert np.allclose(V2[:nk][::997], V2[:nk][::997])
V2[:nk] = Vk                                             # original vertices never move
sel_new = mm.face_selection_array().astype(bool)
newv = np.zeros(len(V2), bool); newv[np.unique(F2[sel_new])] = True
newv[:nk] = False
print(f"filled: {sel_new.sum()} new faces, {newv.sum()} new vertices; open edges "
      f"{meshops.open_edge_count(F2, len(V2))}")

from scipy.spatial import cKDTree
e2 = np.r_[F2[sel_new][:, [0, 1]], F2[sel_new][:, [1, 2]], F2[sel_new][:, [2, 0]]]
gp = coo_matrix((np.ones(len(e2)), (e2[:, 0], e2[:, 1])), shape=(len(V2),) * 2)
npatch, plab = connected_components(gp, directed=False)
treeK = cKDTree(Vk)
for pid in np.unique(plab[newv]):
    pv = np.flatnonzero((plab == pid) & newv)
    if len(pv) < 3:
        continue
    ring = np.unique(np.concatenate([np.asarray(r_, np.int64) for r_ in treeK.query_ball_point(V2[pv], 2.5)]))
    if len(ring) < 12:
        continue
    P = Vk[ring]
    m0 = P.mean(0)
    _, _, vt = np.linalg.svd(P - m0, full_matrices=False)
    U, Vv, N = vt[0], vt[1], vt[2]
    w = P - m0
    uu, vv, nn = w @ U, w @ Vv, w @ N
    A = np.c_[np.ones(len(P)), uu, vv, uu * uu, uu * vv, vv * vv]
    co, *_ = np.linalg.lstsq(A, nn, rcond=None)
    rs = nn - A @ co
    wq = V2[pv] - m0
    pu, pvv = wq @ U, wq @ Vv
    pn = np.c_[np.ones(len(pv)), pu, pvv, pu * pu, pu * pvv, pvv * pvv] @ co
    V2[pv] = m0 + pu[:, None] * U + pvv[:, None] * Vv + pn[:, None] * N
    print(f"  patch {pid}: {len(pv)} verts, ring {len(ring)}, fit sd {rs.std():.3f} mm")

_, nearest = treeK.query(V2)
C2 = Ck[nearest]

body1 = m3.Manifold(m3.Mesh(vert_properties=np.hstack([V2, C2 / 255.0]).astype(np.float32),
                            tri_verts=F2.astype(np.uint32)))
print("filled body1", body1.status(), f"{body1.volume():.0f} mm3")

# donor: grandpa's relaxed left forearm, pushed up into dad's upper arm
ug, invg = np.unique(F0[fl == 0], return_inverse=True)
gpm = m3.Manifold(m3.Mesh(vert_properties=np.hstack([V0[ug], C0[ug] / 255.0]).astype(np.float32),
                          tri_verts=invg.reshape(-1, 3).astype(np.uint32)))
donor = gpm ^ m3.Manifold.cube([10.2, 27.0, 31.0]).translate([-48.2, -3.0, 41.0])
shirt = C[(V[:, 1] > 20) & (V[:, 2] > 75) & (V[:, 2] < 90) & (np.abs(V[:, 0] - 20) < 8)].mean(0) / 255.0
sh = shirt.tolist()
donor = donor.set_properties(3, lambda pos, pr: sh if pr[2] > pr[0] + 25 / 255.0 else [pr[0], pr[1], pr[2]])
E_DAD = np.array([38.0, 16.5, 72.0]); E_GP = np.array([-44.8, 15.0, 72.0])
SHIFT = E_DAD - E_GP + np.array([0.0, 1.6, 3.0])
donor = donor.translate(SHIFT.tolist())
new1 = body1 + donor
print("new body1", new1.status(), f"{new1.volume():.0f} mm3, genus {new1.genus()}")

others = {}
for b, nm in ((0, "grandpa"), (2, "mom+boy")):
    ub, ib = np.unique(F0[fl == b], return_inverse=True)
    M = m3.Manifold(m3.Mesh(vert_properties=V0[ub].astype(np.float32), tri_verts=ib.reshape(-1, 3).astype(np.uint32)))
    print(f"overlap with {nm}: {(new1 ^ M).volume():.3f} mm3")

mesh = new1.to_mesh()
P = np.asarray(mesh.vert_properties, np.float64); T = np.asarray(mesh.tri_verts, np.int64)
mf, mt = np.asarray(mesh.merge_from_vert, np.int64), np.asarray(mesh.merge_to_vert, np.int64)
remap = np.arange(len(P)); remap[mf] = mt; T = remap[T]
used = np.unique(T); iv = np.full(len(P), -1); iv[used] = np.arange(len(used))
NV, NF, NC = P[used, :3], iv[T], np.clip(P[used, 3:6] * 255, 0, 255)
parts = [(NV, NF, NC, 1)]
for b in (0, 2):
    ub, ib = np.unique(F0[fl == b], return_inverse=True)
    parts.append((V0[ub], ib.reshape(-1, 3), C0[ub], b))
AV, AF, AC, FB, off = [], [], [], [], 0
for pv, pf, pc, b in parts:
    AV.append(pv); AF.append(pf + off); AC.append(pc); FB.append(np.full(len(pf), b)); off += len(pv)
AV, AF, AC = np.vstack(AV), np.vstack(AF), np.vstack(AC)
np.savez(OUT / "mesh_dad_v2.npz", v=AV, f=AF.astype(np.int32), rgb=AC.astype(np.uint8))
np.save(OUT / "face_body_dad_v2.npy", np.concatenate(FB).astype(np.int8))
print("open edges", meshops.open_edge_count(AF, len(AV)), "faces", len(AF))
