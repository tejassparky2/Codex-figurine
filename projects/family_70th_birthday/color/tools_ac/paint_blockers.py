"""Paint support blockers (Orca paint_supports="8") into an exported part 3MF, from the blocker mask that
scripts/fragile_fix.py wrote for its fixed part.

Why: the owner chose the automatic glasses fix (2026-12-03, "let's go for 3"). The fixed part then goes through the
usual chain (topology repair, export_parts.py with its pause plan), which renumbers faces and writes a fresh 3MF without
blockers. This maps every 3MF triangle back to the nearest face of the fixed part (centroids, within 0.05 mm, the same
test fragile_fix.export_3mf uses) and paints the ones that were blockers.

usage: python paint_blockers.py <fixed.npz> <blockers.npy> <part.3mf> [<part.3mf.placement.json>]
"""
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

if len(sys.argv) < 4 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0)
npz, blk, dst = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
pl = Path(sys.argv[4]) if len(sys.argv) > 4 else Path(str(dst) + ".placement.json")
P = np.load(npz)
V, F = P["v"].astype(float), P["f"].astype(np.int64)
block = np.load(blk).astype(bool)
assert len(block) == len(F), f"blocker mask has {len(block)} entries, part has {len(F)} faces"
off = np.array(json.load(open(pl))["offset"], float)
zi = zipfile.ZipFile(dst)
obj = [n for n in zi.namelist() if n.startswith("3D/Objects/")][0]
body = zi.read(obj)
if b'paint_supports="8"' in body:
    sys.exit(f"{dst.name}: already has support blockers; nothing done")
i0, i1 = body.index(b"<vertices>"), body.index(b"</vertices>")
vs = np.array(re.findall(rb'x="([^"]+)" y="([^"]+)" z="([^"]+)"', body[i0:i1]), float)
parts = body[i1:].split(b"<triangle ")
tri = np.array([re.match(rb'v1="(\d+)" v2="(\d+)" v3="(\d+)"', p).groups() for p in parts[1:]], np.int64)
dist, nn = cKDTree(V[F].mean(1)).query(vs[tri].mean(1) - off)
pick = block[nn] & (dist <= 0.05)
far = int((block[nn] & (dist > 0.05)).sum())
for i in np.flatnonzero(pick):
    parts[i + 1] = b'paint_supports="8" ' + parts[i + 1]
others = {n: zi.read(n) for n in zi.namelist() if n != obj}
zi.close()
tmp = Path(str(dst) + ".tmp")
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zo:  # level 1 made grandpa 33.6 MiB, over the 30 MiB send limit
    for n, data in others.items():
        zo.writestr(n, data)
    zo.writestr(obj, body[:i1] + b"<triangle ".join(parts))
tmp.replace(dst)
print(f"{dst.name}: {int(pick.sum())} triangles painted as support blockers (mask {int(block.sum())} faces; "
      f"{far} skipped, further than 0.05 mm; max match {dist.max():.3f} mm)")
