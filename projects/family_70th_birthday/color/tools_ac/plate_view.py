"""Grandpa as he lies on the owner's plate, seen from straight above (what a phone photo from above sees).
usage: plate_view.py out.png [elev_deg]   elev = camera tilt from straight down toward the plate front (+y)"""
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(r"C:\Users\tejas\Documents\figurines")
sys.path.insert(0, str(ROOT / "scripts"))
import mesh3mf  # noqa: E402

J = ROOT / "projects" / "family_70th_birthday"
P3 = J / "models" / "parts" / "Family70-Grandpa-U1.3mf"
out = sys.argv[1]
elev = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
tm = mesh3mf.read_3mf(P3)
Vo = np.asarray(tm.meshes[0].vertices, float)
z = np.load(J / "color" / "parts" / "grandpa.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int)
off = (V.min(0) + V.max(0)) / 2 - (Vo.min(0) + Vo.max(0)) / 2
tr = re.findall(r'<item objectid="\d+"[^>]*transform="([^"]+)"', zipfile.ZipFile(P3).read("3D/3dmodel.model").decode())[0]
t = np.array([float(v) for v in tr.split()]).reshape(4, 3)
P = (V - off) @ t[:3] + t[3]                       # plate coordinates
# camera: looks down -Z, tilted by elev about the plate X axis
a = np.radians(elev)
Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
Q = P @ Rx.T
R = np.c_[Q[:, 0], -Q[:, 2], Q[:, 1]]             # render frame: camera along +y = looking down
np.savez(out + ".npz", v=R, f=F, l=L)
print("bbox", R.min(0), R.max(0))
