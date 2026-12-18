"""kada_print.npz -> decimated single-colour part 3MF (Silk Gold, head 1) for tilt_project --tilt-x 0."""
import sys, numpy as np, pymeshlab
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts")); import mesh3mf
z = np.load("kada_print.npz"); ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(z["v"], z["f"]))
ms.meshing_decimation_quadric_edge_collapse(targetfacenum=60000, preservenormal=True, preservetopology=True, qualitythr=0.5)
m = ms.current_mesh(); v, f = m.vertex_matrix(), m.face_matrix(); v = v - [v[:, 0].min(), v[:, 1].min(), v[:, 2].min()]
print("faces", len(f), "size", np.ptp(v, 0).round(2))
mesh3mf.write_bambu_project("kada_part.3mf", [(v, f, [""] * len(f))], ["#EFC13A"], name="SareeCouple-GroomKada")
