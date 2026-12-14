"""Let fragile_gate.py --gcode-dir read the check_ready slice of a READY 3MF (the owner's own settings, embedded in the
file: tree(auto), support_on_build_plate_only=0, threshold 30, 0.16 mm).  slice_cli.py could not slice it (2026-12-14:
"preset not found: machine/Snapmaker U1 (0.4 nozzle)").  The gate maps G-code points with sliced.3mf (item transform +
object bbox); the gate's model V for a 3MF is already in BUILD space, so the reference is an identity item whose
object bbox is V's bbox: G-code (plate) coords = build coords.  Proves it: outer-wall extents vs V bbox.
usage: gate_ready_ref.py READY.3mf SLICE_DIR"""
import sys, re, zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
import pause_plan
f3, sd = Path(sys.argv[1]), Path(sys.argv[2])
V = np.asarray(pause_plan.load_painted(f3)[0], float)
lo, hi = V.min(0), V.max(0)
model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
         '<resources><object id="1" type="model"><mesh><vertices>'
         f'<vertex x="{lo[0]}" y="{lo[1]}" z="{lo[2]}"/><vertex x="{hi[0]}" y="{hi[1]}" z="{hi[2]}"/>'
         '</vertices><triangles/></mesh></object></resources><build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/></build></model>')
with zipfile.ZipFile(sd / "sliced.3mf", "w") as z:
    z.writestr("3D/3dmodel.model", model)
# check: outer-wall XY extents and top Z vs the build-space bbox
typ, zc, xs, ys = None, 0.0, [], []
for ln in open(sd / "plate_1.gcode", errors="ignore"):
    if ln.startswith(";TYPE:"):
        typ = ln[6:].strip()
    elif ln.startswith(";Z:"):
        zc = float(ln[3:])
    elif typ == "Outer wall" and ln.startswith("G1") and " E" in ln:
        mx, my = re.search(r"X([-\d.]+)", ln), re.search(r"Y([-\d.]+)", ln)
        if mx and my:
            xs.append(float(mx.group(1))); ys.append(float(my.group(1)))
print(f"build bbox x {lo[0]:.2f}..{hi[0]:.2f} y {lo[1]:.2f}..{hi[1]:.2f} z {lo[2]:.2f}..{hi[2]:.2f}")
print(f"outer wall x {min(xs):.2f}..{max(xs):.2f} y {min(ys):.2f}..{max(ys):.2f} (top layer z {zc:.2f})")
