"""Map G-code island points back to the export's own object coordinates (Bambu re-places and may turn objects).
usage: python gmap.py <export.3mf> <sliced.3mf> x,y,z [x,y,z ...]  -> object index + local point for each
"""
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import mesh3mf  # noqa: E402

ours = mesh3mf.read_3mf(sys.argv[1]).meshes
z = zipfile.ZipFile(sys.argv[2])
items = re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', z.read("3D/3dmodel.model").decode())
objs = []
for k, (oid, tr) in enumerate(items):
    t = np.array([float(v) for v in tr.split()]).reshape(4, 3)
    R, T = t[:3], t[3]
    name = sorted(n for n in z.namelist() if n.startswith("3D/Objects/"))[k]
    txt = z.read(name).decode()
    vs = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', txt), float)
    # which of our objects: same vertex count
    j = [i for i, m in enumerate(ours) if len(m.vertices) == len(vs)]
    j = j[0] if j else k
    P = np.asarray(ours[j].vertices, float)
    off = (P - vs).mean(0)
    objs.append((j, R, T, off, (vs @ R + T)))
for s in sys.argv[3:]:
    g = np.array([float(v) for v in s.split(",")])
    best = None
    for j, R, T, off, W in objs:
        d = np.linalg.norm(W[:, :2] - g[:2], axis=1).min()
        if best is None or d < best[0]:
            best = (d, j, R, T, off)
    d, j, R, T, off = best
    loc = (g - T) @ np.linalg.inv(R) + off
    print(f"gcode {g} -> object {j} ({['dad', 'mom'][j]}), local {loc.round(2)} (nearest vertex {d:.2f} mm in xy)")
