"""Where do the slicer's supports touch a part?  Reads the real G-code (support interface moves), maps each point back
to the part's model coordinates (sliced.3mf build transform -> print 3MF -> placement offset), casts a ray UP to the
model, and reports what it touches (filament colour, height, and whether it is the glasses = frame colour above
the given height).  usage: python support_contacts.py <name> <slice_dir> [glasses_zmin]
"""
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parents[1]
JOB = H.parent
ROOT = JOB.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "projects" / "family_portrait_compare" / "new_frames"))
import mesh3mf  # noqa: E402
import raycam  # noqa: E402

name, sd = sys.argv[1], Path(sys.argv[2])
gz = float(sys.argv[3]) if len(sys.argv) > 3 else 105.0
NAMES = ["skin", "black", "white", "lblue", "silver", "brown", "red", "gold", "tan", "pink"]
f3 = JOB / "models" / "parts" / f"Family70-{name.capitalize()}-U1.3mf"
pl = json.load(open(str(f3) + ".placement.json"))
ours = np.vstack([np.asarray(m.vertices, float) for m in mesh3mf.read_3mf(f3).meshes])
z = zipfile.ZipFile(sd / "sliced.3mf")
tr = re.findall(r'<item objectid="\d+"[^>]*transform="([^"]+)"', z.read("3D/3dmodel.model").decode())[0]
t = np.array([float(v) for v in tr.split()]).reshape(4, 3)
R, T = t[:3], t[3]
obj = sorted(n for n in z.namelist() if n.startswith("3D/Objects/"))[0]
vs = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', z.read(obj).decode()), float)
off = (ours - vs).mean(0) if len(vs) == len(ours) else ours.mean(0) - vs.mean(0)
P = np.load(H / "parts" / f"{name}.npz")
V, F, L = P["v"].astype(float), P["f"].astype(np.int64), P["l"].astype(int)
sc = raycam.scene_of(V, F)
pts, zc, typ, x, y = [], 0.0, "", None, None
for line in open(sd / "plate_1.gcode", encoding="utf-8", errors="ignore"):
    if line.startswith(";Z:"):
        zc = float(line[3:]); continue
    if line.startswith(";TYPE:"):
        typ = line[6:].strip(); continue
    if line.startswith(("G1", "G0")):
        mx, my, me = re.search(r"X([-\d.]+)", line), re.search(r"Y([-\d.]+)", line), re.search(r"E([-\d.]+)", line)
        if mx: x = float(mx.group(1))
        if my: y = float(my.group(1))
        if me and float(me.group(1)) > 0 and typ.lower().startswith("support interface") and x is not None:
            pts.append((x, y, zc))
G = np.array(pts)
loc = (G - T) @ np.linalg.inv(R) + off - np.array(pl["offset"])          # model coordinates
res = sc.run((loc + [0, 0, 0.02]).astype(np.float32), np.repeat([[0, 0, 1.0]], len(loc), 0).astype(np.float32), output=1)
hit = (res["geomID"] >= 0) & (res["tfar"] < 0.8)
lab = L[res["primID"][hit]]
zz = loc[hit, 2]
print(f"{name}: {len(G)} support-interface moves; {hit.sum()} touch the model from below")
cnt = Counter((NAMES[l], int(z_ // 10) * 10) for l, z_ in zip(lab, zz))
for (c, b), n in sorted(cnt.items(), key=lambda kv: (kv[0][1], kv[0][0])):
    print(f"   {c:7s} at z {b:3d}-{b + 10:3d} mm: {n} moves")
gl = (lab == 1) & (zz >= gz)
print(f"   touching BLACK above z {gz} (glasses): {gl.sum()} moves")
if gl.any():
    q = loc[hit][gl]
    print("   at (model x, y, z):", np.unique(np.round(q / 2) * 2, axis=0)[:20].tolist())
np.save(sd / "contacts_model.npy", np.c_[loc[hit], lab])
