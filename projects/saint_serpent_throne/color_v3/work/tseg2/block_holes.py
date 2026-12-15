"""Support blockers (Orca paint_supports="8") on the inside faces of the pin holes of one exported part, so no support grows into a hole
(2 mm holes bridge by themselves).  Run on the fig.py export BEFORE tilt_project.py (it keeps the paint).  usage: block_holes.py PART-U1.3mf PINS.json PARTNAME"""
import json, re, sys, zipfile
from pathlib import Path
import numpy as np
p3 = Path(sys.argv[1]); pins = [p for p in json.load(open(sys.argv[2])) if sys.argv[3] in p["parts"]]; off = np.array(json.load(open(str(p3) + ".placement.json"))["offset"], float)
zi = zipfile.ZipFile(p3); obj = [n for n in zi.namelist() if n.startswith("3D/Objects/")][0]; body = zi.read(obj); i0, i1 = body.index(b"<vertices>"), body.index(b"</vertices>"); vs = np.array(re.findall(rb'x="([^"]+)" y="([^"]+)" z="([^"]+)"', body[i0:i1]), float) - off
parts = body[i1:].split(b"<triangle "); tri = np.array([re.search(rb'v1="(\d+)" v2="(\d+)" v3="(\d+)"', q).groups() for q in parts[1:]], np.int64); P = vs[tri]; pick = np.zeros(len(tri), bool)
for p in pins:
    ax = np.array(p["axis"], float); ax /= np.linalg.norm(ax); q = P - np.array(p["at"]); t = q @ ax; r = np.linalg.norm(q - t[..., None] * ax, axis=-1); m = (r.max(1) < p["hole_d"] / 2 + 0.35) & (np.abs(t).max(1) < p["depth"] + 0.3) & (np.abs(t).max(1) > 0.5); pick |= m; print(p["at"], "faces blocked", int(m.sum()))
for i in np.flatnonzero(pick): parts[i + 1] = b'paint_supports="8" ' + re.sub(rb' ?paint_supports="[^"]*"', b"", parts[i + 1])
rest = {n: zi.read(n) for n in zi.namelist() if n != obj}; zi.close(); tmp = Path(str(p3) + ".tmp")
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
    [zo.writestr(n, d) for n, d in rest.items()]; zo.writestr(obj, body[:i1] + b"<triangle ".join(parts))
tmp.replace(p3); assert pins and pick.any(), "no hole faces found"
