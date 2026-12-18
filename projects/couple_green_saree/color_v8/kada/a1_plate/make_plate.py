"""Saint pot + 3 saree-groom gold cuff rims (v5) on ONE A1 plate, both Silk Gold (owner 2026-12-19: "Keep both in 1 plate as both are gold").
The skin fillers stay on the U1 (skin colour, 0.08 mm layers for their 0.08 mm size steps)."""
import sys, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[5]; sys.path.insert(0, str(ROOT / "scripts")); import mesh3mf
pot = mesh3mf.read_3mf(ROOT / "projects/saint_serpent_throne/models/print_ready/Pot-U1-upright-glue-READY.3mf").meshes
rim = np.load(ROOT / "projects/couple_green_saree/color_v8/kada/rim2_print.npz")
import pymeshlab
ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(rim["v"], rim["f"]))
ms.meshing_decimation_quadric_edge_collapse(targetfacenum=60000, preservenormal=True, preservetopology=True, qualitythr=0.5)
rv, rf = ms.current_mesh().vertex_matrix(), ms.current_mesh().face_matrix()
objs, off = [], []
for m in pot:
    v = np.asarray(m.vertices, float); f = np.asarray(m.triangles)
    v = v - [(v[:, 0].max() + v[:, 0].min()) / 2, (v[:, 1].max() + v[:, 1].min()) / 2, v[:, 2].min()]
    objs.append((v, f, [""] * len(f))); off.append((128, 128)); print(m.name, len(f), np.ptp(v, 0).round(1))
for k in range(3):
    v = rv - [(rv[:, 0].max() + rv[:, 0].min()) / 2, (rv[:, 1].max() + rv[:, 1].min()) / 2, rv[:, 2].min()]
    objs.append((v, rf, [""] * len(rf))); off.append((108 + 20 * k, 95)); print("rim", len(rf), np.ptp(v, 0).round(1))
mesh3mf.write_bambu_project(sys.argv[1], objs, ["#EFC13A"], offsets=off, name="Pot+GroomRims")
