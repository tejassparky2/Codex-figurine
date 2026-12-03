"""Put a part into the owner's own Snapmaker Orca project (all their print settings), tilted face up, centred on the
plate, with only the pauses given.  Headless: no GUI needed.
usage: tilt_project.py part.3mf owner_template.3mf out.3mf [--tilt-x -45] [--pause Z:HEAD ...]
  part.3mf        our export (paint_color mesh + filament_colour)
  owner_template  a project the owner saved in Snapmaker Orca (machine / process / filament presets are copied)
  --tilt-x        rotation about X in degrees; negative = face (front, -Y) to the sky
  --pause         Z:HEAD (1-based head), written as Orca "Add pause" (M600 on the U1); none by default
The template's own pauses, thumbnails and slice results are dropped."""
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
import mesh3mf  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("part"); ap.add_argument("template"); ap.add_argument("out")
ap.add_argument("--tilt-x", type=float, default=-45.0)
ap.add_argument("--pause", nargs="*", default=[])
a = ap.parse_args()

part = zipfile.ZipFile(a.part)
pobj = next(n for n in part.namelist() if n.startswith("3D/Objects/"))
pxml = part.read(pobj).decode()
pal = json.loads(part.read("Metadata/project_settings.config"))["filament_colour"]
V = np.asarray(mesh3mf.read_3mf(a.part).meshes[0].vertices, float)
name = Path(a.part).stem.replace("-U1", "")

th = np.radians(a.tilt_x)
c, s = np.cos(th), np.sin(th)
R = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])          # row-vector form: p' = p @ R ; th<0 turns -Y (face) up
Q = V @ R
tpl = zipfile.ZipFile(a.template)
cfg = json.loads(tpl.read("Metadata/project_settings.config"))
area = np.array([[float(v) for v in p.split("x")] for p in cfg["printable_area"]])
cx, cy = (area.min(0) + area.max(0)) / 2
t = np.array([cx - (Q[:, 0].min() + Q[:, 0].max()) / 2, cy - (Q[:, 1].min() + Q[:, 1].max()) / 2, -Q[:, 2].min()])
M = np.vstack([R, t])
xf = " ".join(f"{v:.9g}" for v in M.ravel())
front = np.array([0, -1, 0]) @ R
print(f"{name}: tilt {a.tilt_x} deg about X, face normal now {np.round(front, 3)}, "
      f"size on plate {np.round(Q.max(0) - Q.min(0), 1)} mm, centre ({cx:.1f}, {cy:.1f})")

obj_path = f"3D/Objects/{name}_1.model"
root = tpl.read("3D/3dmodel.model").decode()
root = re.sub(r'(<component p:path=")[^"]+(")', rf'\g<1>/{obj_path}\g<2>', root)
root = re.sub(r'(<item objectid="\d+"[^>]*transform=")[^"]+(")', rf'\g<1>{xf}\g<2>', root)
rels = re.sub(r'Target="[^"]+"', f'Target="/{obj_path}"', tpl.read("3D/_rels/3dmodel.model.rels").decode())
ms = tpl.read("Metadata/model_settings.config").decode()
old = re.search(r'<metadata key="name" value="([^"]+)"', ms).group(1)
ms = ms.replace(old, name)
ms = re.sub(r'(<assemble_item [^>]*transform=")[^"]+(")', rf'\g<1>{xf}\g<2>', ms)
src_file = str(Path(a.part).resolve())
ms = re.sub(r'(key="source_file" value=")[^"]+(")', lambda m: m.group(1) + src_file + m.group(2), ms)
for k, v in zip(("x", "y", "z"), t):
    ms = re.sub(rf'(key="source_offset_{k}" value=")[^"]+(")', rf'\g<1>{v:.6f}\g<2>', ms)
ms = "\n".join(ln for ln in ms.splitlines() if not re.search(r'key="(thumbnail_file|thumbnail_no_light_file|top_file|pick_file)"', ln))
cfg["filament_colour"] = pal
pauses = []
for p in a.pause:
    z, h = p.split(":")
    pauses.append(f'<layer top_z="{float(z):.6f}" type="1" extruder="{int(h)}" color="" extra="" gcode="M600"/>')
cg = ('<?xml version="1.0" encoding="utf-8"?>\n<custom_gcodes_per_layer>\n<plate>\n<plate_info id="1"/>\n'
      + "\n".join(pauses) + ('\n' if pauses else '') + '<mode value="MultiAsSingle"/>\n</plate>\n</custom_gcodes_per_layer>\n')
drop = re.compile(r"Metadata/(plate_\d+\.png|plate_\d+_small\.png|plate_no_light_\d+\.png|top_\d+\.png|pick_\d+\.png|plate_\d+\.json|slice_info\.config)$")
with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as zo:
    for n in tpl.namelist():
        if drop.match(n) or n.startswith("3D/Objects/"):
            continue
        if n == "3D/3dmodel.model":
            zo.writestr(n, root)
        elif n == "3D/_rels/3dmodel.model.rels":
            zo.writestr(n, rels)
        elif n == "Metadata/model_settings.config":
            zo.writestr(n, ms)
        elif n == "Metadata/project_settings.config":
            zo.writestr(n, json.dumps(cfg, indent=4))
        elif n == "Metadata/custom_gcode_per_layer.xml":
            zo.writestr(n, cg)
        else:
            zo.writestr(n, tpl.read(n))
    zo.writestr(obj_path, pxml)
print("wrote", a.out, "filaments", pal, "pauses", a.pause or "none")
