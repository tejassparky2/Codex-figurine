"""Map G-code points (x,y,z on the plate) of a part's slice back to the part's model coordinates and say what is there
(nearest face colour, and whether it is the glasses frame).  usage: python gcode_to_model.py <name> <slice_dir> x,y,z ..."""
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parents[1]
JOB = H.parent
sys.path.insert(0, str(JOB.parents[1] / "scripts"))
import mesh3mf  # noqa: E402

NAMES = ["skin", "black", "white", "lblue", "silver", "brown", "red", "gold", "tan", "pink"]
name, sd = sys.argv[1], Path(sys.argv[2])
f3 = JOB / "models" / "parts" / f"Family70-{name.capitalize()}-U1.3mf"
pl = json.load(open(str(f3) + ".placement.json"))
ours = np.vstack([np.asarray(m.vertices, float) for m in mesh3mf.read_3mf(f3).meshes])
z = zipfile.ZipFile(sd / "sliced.3mf")
tr = re.findall(r'<item objectid="\d+"[^>]*transform="([^"]+)"', z.read("3D/3dmodel.model").decode())[0]
t = np.array([float(v) for v in tr.split()]).reshape(4, 3)
obj = sorted(n for n in z.namelist() if n.startswith("3D/Objects/"))[0]
vs = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', z.read(obj).decode()), float)
off = (ours - vs).mean(0) if len(vs) == len(ours) else ours.mean(0) - vs.mean(0)
P = np.load(H / "parts" / f"{name}.npz")
V, F, L = P["v"].astype(float), P["f"].astype(np.int64), P["l"].astype(int)
tree = cKDTree(V[F].mean(1))
for s in sys.argv[3:]:
    g = np.array([float(v) for v in s.split(",")])
    loc = (g - t[3]) @ np.linalg.inv(t[:3]) + off - np.array(pl["offset"])
    d, i = tree.query(loc, k=12)
    labs = [NAMES[L[j]] for j in i]
    print(f"gcode {g} -> model {loc.round(1)}: nearest faces {d.min():.2f} mm away, colours {sorted(set(labs))}")
