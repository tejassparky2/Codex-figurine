"""Paint support blockers (Orca paint_supports="8") on the DOWN-facing triangles inside a box, given in PART
coordinates (the npz frame; the 3MF's placement offset is added), in an exported part 3MF.

Why (2026-12-03): grandma printed straight with the owner's own support settings (tree, supports anywhere, 0.16 mm)
got 6 support touches on free frame, all in one spot under the left glasses arm at the hinge. The fragile gate now
lists such spots (fragile.json slice.bad_touch_xyz, plate coordinates). A blocker under that stretch of arm makes it
print as a short bridge anchored at the hinge and at the head join, so no support has to be pulled off it.
Blockers alone failed on lens tops (arches, 73 mm of overhang wall); use this only on straight stretches anchored at
both ends, and re-slice + re-run the fragile gate afterwards (bridge <= 12 mm).

usage: python blocker_box.py <part.3mf> X0 X1 Y0 Y1 Z0 Z1 [--nz -0.3] [--slot N]
       --slot N: only triangles painted with slot N (1-based, as in the 3MF paint_color codes; 0 = any)
"""
import argparse
import json
import re
import zipfile
from pathlib import Path

import numpy as np

CODES = {b"": 1, b"4": 1, b"8": 2, b"0C": 3, b"1C": 4, b"2C": 5, b"3C": 6}

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("three", type=Path)
ap.add_argument("box", type=float, nargs=6)
ap.add_argument("--nz", type=float, default=-0.3, help="normal z below this = facing down")
ap.add_argument("--slot", type=int, default=0)
a = ap.parse_args()
off = np.array(json.load(open(str(a.three) + ".placement.json"))["offset"], float)
zi = zipfile.ZipFile(a.three)
obj = [n for n in zi.namelist() if n.startswith("3D/Objects/")][0]
body = zi.read(obj)
i0, i1 = body.index(b"<vertices>"), body.index(b"</vertices>")
vs = np.array(re.findall(rb'x="([^"]+)" y="([^"]+)" z="([^"]+)"', body[i0:i1]), float) - off
parts = body[i1:].split(b"<triangle ")
tri = np.array([re.search(rb'v1="(\d+)" v2="(\d+)" v3="(\d+)"', p).groups() for p in parts[1:]], np.int64)
slot = np.array([CODES.get((re.search(rb'paint_color="([0-9A-F]*)"', p) or [b"", b""])[1], 0) for p in parts[1:]])
P = vs[tri]
c = P.mean(1)
n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
x0, x1, y0, y1, z0, z1 = a.box
inb = (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 1] >= y0) & (c[:, 1] <= y1) & (c[:, 2] >= z0) & (c[:, 2] <= z1)
pick = inb & (n[:, 2] < a.nz) & ((slot == a.slot) if a.slot else True)
already = np.array([b'paint_supports="' in p for p in parts[1:]])
new = pick & ~already
for i in np.flatnonzero(new):
    parts[i + 1] = b'paint_supports="8" ' + parts[i + 1]
others = {nm: zi.read(nm) for nm in zi.namelist() if nm != obj}
zi.close()
tmp = Path(str(a.three) + ".tmp")
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zo:
    for nm, data in others.items():
        zo.writestr(nm, data)
    zo.writestr(obj, body[:i1] + b"<triangle ".join(parts))
tmp.replace(a.three)
area = float(0.5 * np.linalg.norm(np.cross(P[new, 1] - P[new, 0], P[new, 2] - P[new, 0]), axis=1).sum())
print(f"{a.three.name}: {int(new.sum())} more triangles blocked ({area:.1f} mm2) in box {a.box}; "
      f"{int((pick & already).sum())} were already blockers; {int(inb.sum())} triangles in the box")
