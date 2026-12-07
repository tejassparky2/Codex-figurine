"""Lighter copy of the final watch (red strap / white face) for the Bambu A1.

watch2_print.npz is a marching-cubes mesh with 0.02 mm edges (550 k faces for a 7 mm part); Bambu Studio's CLI
crashed on it (exit 0xC0000005 after 2.5 s). Each colour region is decimated on its own with its border locked
(pymeshlab quadric, preserveboundary), so the red|white border keeps every vertex and the halves weld back
watertight. Usage: a1_lite.py OUT.3mf [target_faces_per_region]
"""
import sys
from pathlib import Path
import numpy as np, pymeshlab
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import mesh3mf

H = Path(__file__).resolve().parent
d = np.load(H / "watch2_print.npz"); V, F, L = d["v"], d["f"], d["l"]
target = int(sys.argv[2]) if len(sys.argv) > 2 else 40000
parts = []
for lab in (1, 2):
    sub = F[L == lab]; used, inv = np.unique(sub, return_inverse=True)
    ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(V[used], inv.reshape(-1, 3)))
    n = min(target, len(sub))
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=n, preserveboundary=True, boundaryweight=1000,
                                                preservenormal=True, preservetopology=True, qualitythr=0.5,
                                                optimalplacement=True, planarquadric=True)
    m = ms.current_mesh(); parts.append((m.vertex_matrix(), m.face_matrix(), lab))
    print(f"label {lab}: {len(sub)} -> {m.face_number()} faces")
# weld: border vertices are untouched originals, so exact coordinates match
allv = np.vstack([p[0] for p in parts]); off = np.cumsum([0] + [len(p[0]) for p in parts])
allf = np.vstack([p[1] + off[i] for i, p in enumerate(parts)]); alll = np.concatenate([np.full(len(p[1]), p[2]) for p in parts])
uv, inv = np.unique(np.round(allv, 6), axis=0, return_inverse=True); allf = inv.reshape(-1)[allf]
keep = (allf[:, 0] != allf[:, 1]) & (allf[:, 1] != allf[:, 2]) & (allf[:, 0] != allf[:, 2]); allf, alll = allf[keep], alll[keep]
e = np.sort(np.vstack([allf[:, [0, 1]], allf[:, [1, 2]], allf[:, [2, 0]]]), axis=1)
_, cnt = np.unique(e, axis=0, return_counts=True)
print("faces", len(allf), "open edges", int((cnt == 1).sum()), "non-manifold", int((cnt > 2).sum()))
uv = uv - [uv[:, 0].min(), uv[:, 1].min(), uv[:, 2].min()]   # sit on the plate, positive xy
paint = ["" if l == 1 else mesh3mf.PAINT_CODES[1] for l in alll]
mesh3mf.write_bambu_project(sys.argv[1], [(uv, allf, paint)], ["#C8202C", "#F4F4F2"], name="Mom-Watch")
np.savez(H / "A1" / "watch_a1.npz", v=uv, f=allf, l=alll)
print("wrote", sys.argv[1], "size", uv.max(0))
