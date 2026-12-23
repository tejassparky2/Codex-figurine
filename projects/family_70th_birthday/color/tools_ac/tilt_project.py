"""Put a part into the owner's own Snapmaker Orca project (all their print settings), tilted face up, centred on the
plate, with only the pauses given.  Headless: no GUI needed.
usage: tilt_project.py part.3mf owner_template.3mf out.3mf [--tilt-x -45] [--pause Z:HEAD ...]
  part.3mf        our export (paint_color mesh + filament_colour)
  owner_template  a project the owner saved in Snapmaker Orca (machine / process / filament presets are copied)
  --tilt-x        rotation about X in degrees; negative = face (front, -Y) to the sky
  --pause         Z:HEAD (1-based head), written as Orca "Add pause" (M600 on the U1); none by default
  --support-base  MM: paint a support ENFORCER (Orca paint_supports="4") on the model's base: every face whose upright
                  normal points down (z < -0.5) within MM of the lowest point.  Default 2.0 when the part is tilted,
                  0 = off.  Owner rule 2026-12-04 ("for tilted models always paint support like this so it prints
                  right being tilted"): tilted, the flat bottom / soles become a 45 deg overhang facing the plate.
  --layer MM      one layer height for the whole file (default 0.16).  Owner rule 2026-12-05: "from now let all
                  print in 0.16 only by saving 1 hours quality getting loss" -> every READY file is 0.16 top to bottom.
  --fine-from Z   OLD (2026-12-04 rule, retired 2026-12-05): 0.20 mm below Z, 0.16 mm above, as an Orca height-range
                  modifier (Metadata/layer_config_ranges.xml).  Refused unless --mixed-layers is also given (only when
                  the owner asks for it again).  --coarse / --fine set the two heights.
  --range-id      object id in layer_config_ranges.xml: the 1-based object index (default 1; id 2 = the model id was
                  ignored by Snapmaker Orca, tested 2026-12-04)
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
import fastzip  # noqa: E402  (writes the big mesh on all cores)
fastzip.install()

ap = argparse.ArgumentParser()
ap.add_argument("part"); ap.add_argument("template"); ap.add_argument("out")
ap.add_argument("--tilt-x", type=float, help="override the input plan's X tilt (default -45 degrees)")
ap.add_argument("--turn", type=float, help="absolute Z turn before the X tilt")
ap.add_argument("--pause", nargs="*", default=[])
ap.add_argument("--support-base", type=float, default=None)
ap.add_argument("--layer", type=float, default=0.16)
ap.add_argument("--fine-from", type=float, default=None)
ap.add_argument("--mixed-layers", action="store_true")
ap.add_argument("--coarse", type=float, default=0.20)
ap.add_argument("--fine", type=float, default=0.16)
ap.add_argument("--range-id", default=None)
ap.add_argument("--infill", default="gyroid",
                help="sparse_infill_pattern for the figurine (owner 2026-12-07: 'Go for gyroid', after adaptive cubic "
                     "the same day; the template had crosshatch). Pass 'keep' to leave the template's pattern.")
ap.add_argument("--infill-density", default=None,
                help="sparse_infill_density, e.g. 15%% (default: the template's, 10%%)")
a = ap.parse_args()
placement = Path(a.part + ".placement.json")
planned = json.loads(placement.read_text()) if placement.is_file() else {}
baked = planned.get("turn_deg", 0.0)
requested = baked if a.turn is None else a.turn
if a.tilt_x is None:
    a.tilt_x = planned.get("tilt_x", -45.0)
if planned.get("pauses") and not a.pause:
    if requested != baked or a.tilt_x != planned.get("tilt_x", -45.0):
        ap.error("changing orientation with an existing pause plan requires new --pause heights")
    a.pause = [f"{z}:{head}" for z, head in planned["pauses"]]
if a.fine_from is not None and not a.mixed_layers:
    sys.exit("--fine-from refused: owner rule 2026-12-05 = 0.16 mm for the whole print (RULES 5.13). "
             "Add --mixed-layers only if the owner asks for 0.20/0.16 again.")

part = zipfile.ZipFile(a.part)
pobj = next(n for n in part.namelist() if n.startswith("3D/Objects/"))
pxml = part.read(pobj).decode()
pal = json.loads(part.read("Metadata/project_settings.config"))["filament_colour"]
V = np.asarray(mesh3mf.read_3mf(a.part).meshes[0].vertices, float)
name = Path(a.part).stem.replace("-U1", "")

th = np.radians(a.tilt_x)
c, s = np.cos(th), np.sin(th)
R = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])          # row-vector form: p' = p @ R ; th<0 turns -Y (face) up
angle = np.radians(requested - baked)
c, s = np.cos(angle), np.sin(angle)
R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) @ R
Q = V @ R
tpl = zipfile.ZipFile(a.template)
cfg = json.loads(tpl.read("Metadata/project_settings.config"))
area = np.array([[float(v) for v in p.split("x")] for p in cfg["printable_area"]])
cx, cy = (area.min(0) + area.max(0)) / 2
t = np.array([cx - (Q[:, 0].min() + Q[:, 0].max()) / 2, cy - (Q[:, 1].min() + Q[:, 1].max()) / 2, -Q[:, 2].min()])
M = np.vstack([R, t])
xf = " ".join(f"{v:.9g}" for v in M.ravel())
front = np.array([0, -1, 0]) @ R
print(f"{name}: turn {requested} deg about Z, tilt {a.tilt_x} deg about X, face normal now {np.round(front, 3)}, "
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
sb = a.support_base if a.support_base is not None else (2.0 if abs(a.tilt_x) > 1e-6 else 0.0)
if sb > 0:
    i0, i1 = pxml.index("<vertices>"), pxml.index("</vertices>")
    vs = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', pxml[i0:i1]), float)
    head, rest = pxml[:i1], pxml[i1:].split("<triangle ")
    tri = np.array([re.search(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"', q).groups() for q in rest[1:]], np.int64)
    T = vs[tri]
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ar = np.linalg.norm(nrm, axis=1)
    nz = nrm[:, 2] / np.maximum(ar, 1e-12)
    pick = (nz < -0.5) & (T[:, :, 2].max(1) <= vs[:, 2].min() + sb)
    for k in np.nonzero(pick)[0]:
        q = re.sub(r' paint_supports="[^"]*"', "", rest[k + 1])
        rest[k + 1] = 'paint_supports="4" ' + q
    pxml = head + "<triangle ".join(rest)
    print(f"support enforcer painted on the base: {int(pick.sum()):,} faces, {ar[pick].sum() / 2:.1f} mm2 "
          f"(within {sb} mm of the bottom, facing down)")
pauses = []
for p in a.pause:
    z, h = p.split(":")
    pauses.append(f'<layer top_z="{float(z):.6f}" type="1" extruder="{int(h)}" color="" extra="" gcode="M600"/>')
cg = ('<?xml version="1.0" encoding="utf-8"?>\n<custom_gcodes_per_layer>\n<plate>\n<plate_info id="1"/>\n'
      + "\n".join(pauses) + ('\n' if pauses else '') + '<mode value="MultiAsSingle"/>\n</plate>\n</custom_gcodes_per_layer>\n')
lcr = None


def list_layer_height(cfg):
    # Orca's GUI keeps only the keys listed in different_settings_to_system[0] as changes to the named print preset
    # and resets every other key to the preset value (owner's GUI slice 2026-12-05). The CLI reads layer_height
    # directly. verify_3mf.py fails a file whose layer_height differs from its preset without this.
    dif = cfg.get("different_settings_to_system")
    if isinstance(dif, list) and dif:
        keys = [k for k in dif[0].split(";") if k]
        if "layer_height" not in keys:
            dif[0] = ";".join(sorted(keys + ["layer_height"]))


if a.infill != "keep":
    cfg["sparse_infill_pattern"] = a.infill
    if a.infill_density:
        cfg["sparse_infill_density"] = a.infill_density if a.infill_density.endswith("%") else a.infill_density + "%"
    dif = cfg.get("different_settings_to_system")
    if isinstance(dif, list) and dif:
        keys = [k for k in dif[0].split(";") if k]
        need = [k for k in ("sparse_infill_pattern", "sparse_infill_density") if k not in keys]
        if need:
            dif[0] = ";".join(sorted(keys + need))
    print(f"infill: {cfg['sparse_infill_pattern']} {cfg.get('sparse_infill_density')}, walls {cfg.get('wall_loops')}")

if a.fine_from is None:
    cfg["layer_height"] = f"{a.layer:g}"
    cfg["initial_layer_print_height"] = f"{a.layer:g}"
    if not re.match(rf"{a.layer:.2f}mm", str(cfg.get("print_settings_id", ""))):
        list_layer_height(cfg)
    print(f"layers: {a.layer:g} mm for the whole print (preset {cfg.get('print_settings_id')})")
else:
    cfg["layer_height"] = f"{a.coarse:g}"
    list_layer_height(cfg)
    top =float(Q[:, 2].max() - Q[:, 2].min()) + 1.0
    oid = a.range_id or "1"   # 1-based object index; the model id (2) was ignored by Snapmaker Orca (tested 2026-12-04)
    lcr = (f'<?xml version="1.0" encoding="utf-8"?>\n<objects>\n <object id="{oid}">\n'
           f'  <range min_z="{a.fine_from:.4f}" max_z="{top:.4f}">\n'
           f'   <option opt_key="extruder">0</option>\n   <option opt_key="layer_height">{a.fine:g}</option>\n'
           '  </range>\n </object>\n</objects>\n')
    print(f"layers: {a.coarse:g} mm to {a.fine_from:.2f} mm, {a.fine:g} mm from there to the top (object id {oid})")
drop = re.compile(r"Metadata/(layer_config_ranges\.xml|plate_\d+\.png|plate_\d+_small\.png|plate_no_light_\d+\.png|top_\d+\.png|pick_\d+\.png|plate_\d+\.json|slice_info\.config)$")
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
            import sys as _s; from pathlib import Path as _P; _s.path.insert(0, str(_P(__file__).resolve().parents[4] / "scripts" / "qa")); import unlisted_settings as _US
            _r = _US.align(cfg)                      # what his Orca puts back when it opens the file (first layer 0.20): the file says so itself, so our slice = his slice (2026-12-23)
            if _r: print("set to the preset, as his slicer does:", ", ".join(f"{k} {b} -> {v}" for k, v, b in _r))
            zo.writestr(n, json.dumps(cfg, indent=4))
        elif n == "Metadata/custom_gcode_per_layer.xml":
            zo.writestr(n, cg)
        else:
            zo.writestr(n, tpl.read(n))
    if "Metadata/custom_gcode_per_layer.xml" not in tpl.namelist():
        # a template saved without any pause has no such file: write ours anyway, or the pauses vanish silently
        # (Dot's finding, 2026-12-05)
        zo.writestr("Metadata/custom_gcode_per_layer.xml", cg)
    zo.writestr(obj_path, pxml)
    if lcr:
        zo.writestr("Metadata/layer_config_ranges.xml", lcr)
# read the written file back: the pauses in it must be exactly the ones asked for
with zipfile.ZipFile(a.out) as zc:
    got = re.findall(r'<layer top_z="([^"]+)" type="1" extruder="(\d+)"', zc.read("Metadata/custom_gcode_per_layer.xml").decode())
want = [(f"{float(z):.6f}", str(int(h))) for z, h in (p.split(":") for p in a.pause)]
if sorted(got) != sorted(want):
    sys.exit(f"PAUSE CHECK FAILED: asked {want}, file has {got}")
print("wrote", a.out, "filaments", pal, "pauses", a.pause or "none", f"(read back: {len(got)} pause(s) OK)")
