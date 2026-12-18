"""Decimate a seam cover (print frame) and write a 1-colour project 3MF as input for a1_base_project.py."""
import sys, numpy as np, pymeshlab
sys.path.insert(0, "../../../../scripts"); import mesh3mf
pre, hexc, name = sys.argv[1], sys.argv[2], sys.argv[3]
z = np.load(f"{pre}_print.npz"); V, F = z["v"].astype(float), z["f"].astype(np.int64)
ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(V, F))
ms.meshing_decimation_quadric_edge_collapse(targetfacenum=40000, preservenormal=True, preservetopology=True, qualitythr=0.5, optimalplacement=True, planarquadric=True)
m = ms.current_mesh(); v, f = m.vertex_matrix(), m.face_matrix()
e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); _, c = np.unique(e, axis=0, return_counts=True)
from scipy.spatial import cKDTree
dev = cKDTree(V).query(v)[0]
v = v - [v[:, 0].min() - 2, v[:, 1].min() - 2, v[:, 2].min()]
print(f"{name}: {len(F)} -> {len(f)} faces, open {int((c == 1).sum())}, non-manifold {int((c > 2).sum())}, vertex move max {dev.max():.4f} mm, size {np.ptp(v, 0).round(2)}")
mesh3mf.write_bambu_project(f"A1/{name}-in.3mf", [(v, f, [""] * len(f))], [hexc], name=name)
