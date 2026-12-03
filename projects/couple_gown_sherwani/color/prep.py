"""Couple gown + sherwani: printable mesh for colouring, from intake/mesh.npz (Tripo GLB, 150 mm, welded).
- 3 bodies in: the couple + the bride's two dangling earrings (separate shells at x -27/+0, z 92-104);
- quadric decimation (topology kept) to about 2.4 M faces, then one manifold union so the earrings join the head
  (an earring that does not touch is reported: it would print floating);
- per-face texture colour from the full-resolution source (nearest source face + normal agreement).
out: printable.npz (v, f, rgb)
"""
import sys
from pathlib import Path

import numpy as np
import manifold3d as m3
import pymeshlab as ml
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
import meshops  # noqa: E402
from pipeline.parts import face_components  # noqa: E402

J = Path(__file__).resolve().parents[1]
z = np.load(J / "intake" / "mesh.npz")
V0, F0, C0 = z["v"].astype(float), z["f"].astype(np.int64), z["rgb"].astype(float)
TARGET = 2_400_000

src_cen = V0[F0].mean(1)
src_n, _ = meshops.face_normals_areas(V0, F0)
src_rgb = C0[F0].mean(1)
tree = cKDTree(src_cen)

body = face_components(F0, len(V0))
mans = []
for b in range(body.max() + 1):
    u, inv = np.unique(F0[body == b], return_inverse=True)
    f = inv.reshape(-1, 3)
    if len(f) > 100_000:
        ms = ml.MeshSet()
        ms.add_mesh(ml.Mesh(vertex_matrix=V0[u], face_matrix=f.astype(np.int32)))
        ms.meshing_decimation_quadric_edge_collapse(targetfacenum=TARGET, preservetopology=True, preservenormal=True,
                                                    optimalplacement=True, qualitythr=0.4)
        m = ms.current_mesh()
        v, f = m.vertex_matrix(), m.face_matrix()
    else:
        v = V0[u]
    M = m3.Manifold(m3.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))
    if M.status() != m3.Error.NoError:
        raise SystemExit(f"body {b}: not manifold: {M.status()}")
    print(f"body {b}: {len(f):,} faces, volume {M.volume():.1f} mm3")
    mans.append(M)
U = mans[0]
main_v = np.asarray(U.to_mesh().vert_properties, float)[:, :3]
mt = cKDTree(main_v)
for M in mans[1:]:
    ev = np.asarray(M.to_mesh().vert_properties, float)[:, :3]
    d, i = mt.query(ev)
    j = int(d.argmin())
    a, b = ev[j], main_v[i[j]]
    u = (b - a) / max(np.linalg.norm(b - a), 1e-6)
    # earring hangs 0.27-0.5 mm off the lobe (measured): a 0.6 mm radius peg, 0.5 mm into each side, joins it
    p0, p1 = a - 0.5 * u, b + 0.5 * u
    peg = m3.Manifold.batch_hull([m3.Manifold.sphere(0.6, 24).translate(tuple(p0)),
                                  m3.Manifold.sphere(0.6, 24).translate(tuple(p1))])
    print(f"earring peg: gap {d[j]:.2f} mm at {np.round(a, 2).tolist()}")
    U = U + M + peg
parts = U.decompose()
print(f"after union: {len(parts)} bodies, volumes {[round(p.volume(), 1) for p in parts]}")
mesh = U.to_mesh()
V = np.asarray(mesh.vert_properties, float)[:, :3]
F = np.asarray(mesh.tri_verts, np.int64)
print(f"{len(F):,} faces, size {np.round(np.ptp(V, 0), 2)} mm, open edges {meshops.open_edge_count(F, len(V))}")

cen = V[F].mean(1)
nrm, _ = meshops.face_normals_areas(V, F)
d, idx = tree.query(cen, k=8, workers=-1)
score = d + 0.3 * (1 - np.einsum("fkd,fd->fk", src_n[idx], nrm))
rgb = src_rgb[idx[np.arange(len(F)), score.argmin(1)]]
print(f"colour transfer: nearest median {np.median(d[:, 0]):.3f} mm, p99 {np.percentile(d[:, 0], 99):.3f} mm")
np.savez(Path(__file__).resolve().parent / "printable.npz", v=V, f=F.astype(np.int32), rgb=rgb.astype(np.uint8))
