"""Family 70th (task b81115a5): dad's left arm -> hanging relaxed at his side (owner 2026-12-01, option 2).

Tripo made dad's hidden left forearm bend behind his back with the hand flat on his lower back. We:
  1. remove the old forearm + hand from body 1 (grandma+dad+girl):
       R1 = the arm root beyond the torso side (box, no torso there),
       R2 = hull of the hand/forearm points proud of the fitted back surface (expanded),
     and refill the back where R2 cut into it with a slab under the fitted back surface;
  2. copy grandpa's relaxed hanging left forearm + hand (same sleeve-with-cuff style, adult hand),
     recolour its blue sleeve to dad's white shirt, move it to dad's elbow;
  3. add an elbow ball, union everything (manifold3d), carry vertex colours as properties;
  4. check: watertight, 1 body, ZERO overlap with mom+boy (body 2) and grandpa (body 0).
in : ../models/check/mesh.npz, face_body.npy        out: edit/mesh_dad.npz (all three bodies) + renders
All coordinates are mm in the print frame (Z up, front -Y), measured on this mesh (see README).
"""
import sys
from pathlib import Path

import numpy as np
import manifold3d as m3

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import meshops  # noqa: E402

D = Path(__file__).resolve().parents[1] / "models" / "check"
OUT = Path(__file__).resolve().parent
z = np.load(D / "mesh.npz")
V, F, C = z["v"].astype(np.float64), z["f"].astype(np.int64), z["rgb"].astype(np.float64)
fl = np.load(D / "face_body.npy")

E_DAD = np.array([38.0, 16.5, 72.0])        # dad's left elbow centre
E_GP = np.array([-44.8, 15.0, 72.0])        # grandpa's left elbow centre
ARM_AXIS = np.array([[38.5, 90.0], [38.5, 72.0], [32.0, 66.5], [29.0, 61.0], [27.0, 57.5]])  # (x, z)


def to_manifold(Vs, Fs, Cs):
    u, inv = np.unique(Fs, return_inverse=True)
    props = np.hstack([Vs[u], Cs[u] / 255.0]).astype(np.float32)
    return m3.Manifold(m3.Mesh(vert_properties=props, tri_verts=inv.reshape(-1, 3).astype(np.uint32)))


def from_manifold(M):
    mesh = M.to_mesh()
    P = np.asarray(mesh.vert_properties, np.float64)
    T = np.asarray(mesh.tri_verts, np.int64)
    # weld property seams with manifold's own merge vectors (EXP-084), not by position
    mf = np.asarray(mesh.merge_from_vert, np.int64)
    mt = np.asarray(mesh.merge_to_vert, np.int64)
    remap = np.arange(len(P))
    remap[mf] = mt
    T = remap[T]
    used = np.unique(T)
    inv = np.full(len(P), -1, np.int64)
    inv[used] = np.arange(len(used))
    return P[used, :3], inv[T], np.clip(P[used, 3:6] * 255.0, 0, 255)


def body(b):
    return to_manifold(V, F[fl == b], C)


def seg_dist(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def axis_dist(xz):
    return np.min([seg_dist(xz, ARM_AXIS[i], ARM_AXIS[i + 1]) for i in range(len(ARM_AXIS) - 1)], axis=0)


def box(x0, x1, y0, y1, z0, z1):
    return m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


# ---------------------------------------------------------------- 1. remove the old forearm
B1 = V[np.unique(F[fl == 1])]
nrm = np.zeros_like(V)
fn, _ = meshops.face_normals_areas(V, F)
for k in range(3):
    np.add.at(nrm, F[:, k], fn)
nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
idx1 = np.unique(F[fl == 1])
P1, N1 = V[idx1], nrm[idx1]
reg = (P1[:, 0] > 16) & (P1[:, 0] < 37) & (P1[:, 2] > 52) & (P1[:, 2] < 80) & (P1[:, 1] > 12)
far = axis_dist(P1[:, [0, 2]]) > 6.5
back = reg & far & (N1[:, 1] > 0.35)
X = P1[back]
A = np.c_[np.ones(len(X)), X[:, 0], X[:, 2], X[:, 0] ** 2, X[:, 0] * X[:, 2], X[:, 2] ** 2]
w = np.ones(len(X), bool)
for _ in range(4):                                       # robust quadratic fit of the back surface
    coef, *_ = np.linalg.lstsq(A[w], X[w, 1], rcond=None)
    res = X[:, 1] - A @ coef
    w = np.abs(res) < max(0.4, 2.5 * np.std(res[w]))
print(f"back fit: {back.sum()} pts, residual sd {np.std(res[w]):.3f} mm")


def f_back(x, zz):
    return coef[0] + coef[1] * x + coef[2] * zz + coef[3] * x * x + coef[4] * x * zz + coef[5] * zz * zz


inR2 = (P1[:, 0] > 22) & (P1[:, 0] < 37) & (P1[:, 2] > 55.5) & (P1[:, 2] < 71) \
    & (axis_dist(P1[:, [0, 2]]) < 7.5)
proud = inR2 & (P1[:, 1] - f_back(P1[:, 0], P1[:, 2]) > 0.35)
H = P1[proud]
c = H.mean(0)
Hx = H + 0.7 * (H - c) / np.maximum(np.linalg.norm(H - c, axis=1, keepdims=True), 1e-9)
Hx = np.vstack([Hx, H + [0, 0.8, 0]])
R2 = m3.Manifold.hull_points(Hx.astype(np.float32))
R1 = box(35.6, 45.0, 4.0, 30.0, 57.0, 71.5)
print(f"R2 hull from {proud.sum()} proud points, bbox {np.round(H.min(0), 1)} .. {np.round(H.max(0), 1)}")

# slab under the fitted back surface, to refill what R2 cut out of the torso
gx = np.linspace(20, 37, 69)
gz = np.linspace(54, 73, 77)
XX, ZZ = np.meshgrid(gx, gz)
YT = f_back(XX, ZZ)
nx, nz = len(gx), len(gz)
top = np.c_[XX.ravel(), YT.ravel(), ZZ.ravel()]
bot = np.c_[XX.ravel(), np.full(nx * nz, 12.0), ZZ.ravel()]
SV = np.vstack([top, bot])
tri = []
for j in range(nz - 1):
    for i in range(nx - 1):
        a, b, cc, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i, (j + 1) * nx + i + 1
        tri += [[a, cc, b], [b, cc, d]]                    # top (normal +y)
        o = nx * nz
        tri += [[o + a, o + b, o + cc], [o + b, o + d, o + cc]]   # bottom (normal -y)
for i in range(nx - 1):                                    # sides
    for j0, flip in ((0, False), (nz - 1, True)):
        a, b = j0 * nx + i, j0 * nx + i + 1
        q = [[a, b, nx * nz + a], [b, nx * nz + b, nx * nz + a]]
        tri += [t[::-1] for t in q] if flip else q
for j in range(nz - 1):
    for i0, flip in ((0, True), (nx - 1, False)):
        a, b = j * nx + i0, (j + 1) * nx + i0
        q = [[a, b, nx * nz + a], [b, nx * nz + b, nx * nz + a]]
        tri += [t[::-1] for t in q] if flip else q
SC = np.tile([[0.0, 0.0, 0.0]], (len(SV), 1))
slab = m3.Manifold(m3.Mesh(vert_properties=np.hstack([SV, SC]).astype(np.float32),
                           tri_verts=np.array(tri, np.uint32)))
if slab.status() != m3.Error.NoError or slab.volume() <= 0:
    slab = m3.Manifold(m3.Mesh(vert_properties=np.hstack([SV, SC]).astype(np.float32),
                               tri_verts=np.array(tri, np.uint32)[:, ::-1].copy()))
print("slab", slab.status(), f"{slab.volume():.0f} mm3")
patch = slab ^ R2 ^ box(20, 35.3, 12, 40, 54, 73)

# ---------------------------------------------------------------- 2. donor forearm from grandpa
shirt = C[np.unique(F[fl == 1])][(P1[:, 1] > 20) & (P1[:, 2] > 75) & (P1[:, 2] < 90)
                                 & (np.abs(P1[:, 0] - 20) < 8)].mean(0)
print("dad shirt colour", np.round(shirt))
gp = body(0)
donor = gp ^ box(-48.2, -38.0, -3.0, 24.0, 41.0, 71.0)
sh = (shirt / 255.0).tolist()


def recolour(pos, props):
    r, g, b = props[0], props[1], props[2]
    return sh if b > r + 25 / 255.0 else [r, g, b]


donor = donor.set_properties(3, recolour)
donor = donor.translate((E_DAD - E_GP + np.array([0.0, 1.6, 0.0])).tolist())   # 1.6 mm back: clear the boy
print("donor", donor.status(), f"{donor.volume():.0f} mm3")
ball = m3.Manifold.sphere(4.6, 48).set_properties(3, lambda pos, props: sh).translate(E_DAD.tolist())
patch = patch.set_properties(3, lambda pos, props: sh)

# ---------------------------------------------------------------- 3. assemble
B1m = body(1)
new1 = ((B1m - R1 - R2) + patch) + donor + ball
print("new body1", new1.status(), f"volume {new1.volume():.0f} (was {B1m.volume():.0f}) mm3, genus {new1.genus()}")
others = {"grandpa": body(0), "mom+boy": body(2)}
for k, M in others.items():
    print(f"overlap with {k}: {(new1 ^ M).volume():.3f} mm3")

NV, NF, NC = from_manifold(new1)
parts = [(NV, NF, NC)]
for b in (0, 2):
    sel = F[fl == b]
    u, inv = np.unique(sel, return_inverse=True)
    parts.append((V[u], inv.reshape(-1, 3), C[u]))
allV, allF, allC, fb, off = [], [], [], [], 0
for i, (pv, pf, pc) in enumerate(parts):
    allV.append(pv); allF.append(pf + off); allC.append(pc); fb.append(np.full(len(pf), [1, 0, 2][i])); off += len(pv)
AV, AF, AC = np.vstack(allV), np.vstack(allF), np.vstack(allC)
np.savez(OUT / "mesh_dad.npz", v=AV, f=AF.astype(np.int32), rgb=AC.astype(np.uint8))
np.save(OUT / "face_body_dad.npy", np.concatenate(fb).astype(np.int8))
print("open edges", meshops.open_edge_count(AF, len(AV)), "faces", len(AF))
