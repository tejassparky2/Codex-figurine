"""shim{0.5,1.0,1.5}_print.npz -> one skin-colour part 3MF (Apricot #E6BAA8), 2 copies of each thickness in rows, for tilt_project --tilt-x 0."""
import sys, numpy as np, pymeshlab
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts")); import mesh3mf
V, Fs, n = [], [], 0
for row, T in enumerate((0.44, 0.52, 0.60, 0.68, 0.76, 0.84)):
    z = np.load(f"shim3_{T:.2f}_print.npz"); ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(z["v"], z["f"]))
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=30000, preservenormal=True, preservetopology=True, qualitythr=0.5)
    m = ms.current_mesh(); v, f = m.vertex_matrix(), m.face_matrix(); v = v - v.min(0)
    for k in range(2):
        V.append(v + [k * (np.ptp(v[:, 0]) + 5), row * (np.ptp(v[:, 1]) + 5), 0]); Fs.append(f + n); n += len(v)
    print(T, "faces", len(f), "size", np.ptp(v, 0).round(2))
v = np.vstack(V); f = np.vstack(Fs)
mesh3mf.write_bambu_project("shim3_part.3mf", [(v, f, [""] * len(f))], ["#E6BAA8"], name="SareeCouple-GroomWristShims")
