"""Family 70th: printable mesh for colouring (from the UNEDITED master, models/check/mesh.npz).
- keeps the 3 Tripo bodies separate (0 grandpa | 1 grandma+dad+girl | 2 mom+boy), each closed;
- quadric decimation per body (topology preserved) to about 2.6 M faces in total;
- soles cut flat: everything below z = CUT removed (flat-soles-for-gluing), then rescaled to 150 mm;
- per-face texture colour transferred from the full-resolution source (nearest source face + normal agreement).
out: printable.npz (v, f, body, rgb)
"""
import sys
from pathlib import Path

import numpy as np
import manifold3d as m3
import pymeshlab as ml
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import meshops  # noqa: E402

J = Path(__file__).resolve().parents[1]
z = np.load(J / "models" / "check" / "mesh.npz")
V0, F0, C0 = z["v"].astype(float), z["f"].astype(np.int64), z["rgb"].astype(float)
fl = np.load(J / "models" / "check" / "face_body.npy")
CUT, H = 1.0, 150.0
TARGET = {0: 700_000, 1: 1_150_000, 2: 800_000}

src_cen = V0[F0].mean(1)
src_n, _ = meshops.face_normals_areas(V0, F0)
src_rgb = C0[F0].mean(1)
tree = cKDTree(src_cen)

Vs, Fs, Bs, off = [], [], [], 0
for b in (0, 1, 2):
    u, inv = np.unique(F0[fl == b], return_inverse=True)
    ms = ml.MeshSet()
    ms.add_mesh(ml.Mesh(vertex_matrix=V0[u], face_matrix=inv.reshape(-1, 3).astype(np.int32)))
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=TARGET[b], preservetopology=True,
                                                preservenormal=True, optimalplacement=True, qualitythr=0.4)
    m = ms.current_mesh()
    M = m3.Manifold(m3.Mesh(vert_properties=m.vertex_matrix().astype(np.float32),
                            tri_verts=m.face_matrix().astype(np.uint32)))
    if M.status() != m3.Error.NoError:
        raise SystemExit(f"body {b}: not manifold after decimation: {M.status()}")
    M = M.trim_by_plane([0.0, 0.0, 1.0], CUT)              # keep z >= CUT: flat soles
    mesh = M.to_mesh()
    v = np.asarray(mesh.vert_properties, float)[:, :3]
    f = np.asarray(mesh.tri_verts, np.int64)
    print(f"body {b}: {len(f):,} faces, volume {M.volume():.0f} mm3, genus {M.genus()}")
    Vs.append(v); Fs.append(f + off); Bs.append(np.full(len(f), b)); off += len(v)
V = np.vstack(Vs); F = np.vstack(Fs); B = np.concatenate(Bs)
V[:, 2] -= V[:, 2].min()
s = H / V[:, 2].max()
V *= s
print(f"scale after cut {s:.4f}; size {np.round(np.ptp(V, 0), 2)} mm; open edges {meshops.open_edge_count(F, len(V))}")

# colour transfer (source in the pre-scale frame: map back)
cen = V[F].mean(1) / s
cen[:, 2] += CUT
nrm, _ = meshops.face_normals_areas(V, F)
d, idx = tree.query(cen, k=8, workers=-1)
score = d + 0.3 * (1 - np.einsum("fkd,fd->fk", src_n[idx], nrm))
best = idx[np.arange(len(F)), score.argmin(1)]
rgb = src_rgb[best]
print(f"colour transfer: nearest median {np.median(d[:, 0]):.3f} mm, p99 {np.percentile(d[:, 0], 99):.3f} mm")
zf = V[F][:, :, 2]
print("flat sole contact (z < 0.05):", f"{(0.5 * np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]], V[F[:,2]]-V[F[:,0]]), axis=1))[zf.max(1) < 0.05].sum():.0f} mm2")
np.savez(Path(__file__).resolve().parent / "printable.npz", v=V, f=F.astype(np.int32), body=B.astype(np.int8),
         rgb=rgb.astype(np.uint8))
