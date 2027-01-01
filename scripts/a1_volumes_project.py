"""Several closed bodies = ONE Bambu object with one filament per body (exact colour borders, also inside), sliced and checked.
a1_volumes_project.py TEMPLATE.3mf OUT.3mf WORK body.npz:FILAMENT[:group] ... [key=value ...]
TEMPLATE = any finished A1 project of a1_base_project.py with the same colours (its settings, colours and flush matrix are kept; key=value changes one).
Same group = one object; coordinates are kept (0,0 = plate centre 128,128), nothing is turned or arranged.  Bambu crashes on a hand-made project WITHOUT project settings + plate: that is why the template is needed."""
import json, re, shutil, subprocess, sys, uuid, zipfile, numpy as np
from pathlib import Path
BAMBU = r"C:\Program Files\Bambu Studio\bambu-studio.exe"
tpl, out, work = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]); items = [a for a in sys.argv[4:] if "=" not in a]; SET = dict(a.strip().split("=", 1) for a in sys.argv[4:] if "=" in a)
CEN = SET.pop("centre", "128"); EXE = r"C:\Program Files\Snapmaker_Orca\snapmaker-orca.exe" if SET.pop("slicer", "") == "orca" else BAMBU      # slicer=orca centre=135 + a U1 READY file as TEMPLATE: the same bodies for the U1
PART = {q: SET.pop(q) for q in list(SET) if q.startswith('part')}      # part3.sparse_infill_density=7%  one body only
OBJ = {q: SET.pop(q) for q in list(SET) if re.match(r'obj\d+\.', q)}      # obj1.brim_type=outer_only  one object (group) only, in the order of the groups; brim works per object, not per part
PAUSE = [q.split(':') for q in SET.pop('pause', '').split(',') if q]      # pause=4.2:3,4.2:4  stop BEFORE the layer whose top is 4.2 to change the spool of filament 3 and 4 (U1: M600 of that head; A1: one plain stop per height, the slots in the hotend at the stop are printed below)
LOW = SET.pop('low', None)      # low=Z:key:value  a setting of the first object from the plate up to Z, e.g. low=31:sparse_infill_density:7%  (a per-body setting wins over it)
Z = zipfile.ZipFile(tpl); obj, comp, groups, k = [], [], {}, 0; SUB = {"BLOCK": "support_blocker", "SUPPORT": "support_enforcer", "MOD": "modifier_part"}      # body.npz:BLOCK = no supports inside this body, body.npz:SUPPORT = supports here, body.npz:MOD:group + partN.sparse_infill_density=100% = this region of the group gets other settings (heavier head)
for a in items:
    p, *r = a.split(":"); e = r[0]; g = r[1] if len(r) > 1 else "1"; z = np.load(p); v, f = z["v"], z["f"]; k += 1; groups.setdefault(g, []).append((k, e, Path(p).stem.replace("p_", ""), len(f)))
    obj.append(f'<object id="{k}" type="model"><mesh><vertices>' + "".join('<vertex x="%.5f" y="%.5f" z="%.5f"/>' % tuple(x) for x in v) + "</vertices><triangles>" + "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(x) for x in f) + "</triangles></mesh></object>")
# two different parts that lie INTO each other on the plate print as one piece (golf gold line + flag plate, owner photo 2 Jan 2027): stop, unless overlap_ok=1
if not int(SET.pop("overlap_ok", 0)):
    import manifold3d as mf_
    S_ = [(a.split(":")[0], mf_.Manifold(mf_.Mesh(np.asarray(np.load(a.split(":")[0])["v"], np.float32), np.asarray(np.load(a.split(":")[0])["f"], np.uint32)))) for a in items if a.split(":")[1] not in SUB]
    for i_ in range(len(S_)):
        for j_ in range(i_):
            A_, B_ = S_[i_][1].bounding_box(), S_[j_][1].bounding_box()
            if all(A_[q] < B_[q + 3] and B_[q] < A_[q + 3] for q in range(3)):
                o_ = (S_[i_][1] ^ S_[j_][1]).volume()
                if o_ > 1.: sys.exit(f"STOP: {Path(S_[i_][0]).name} and {Path(S_[j_][0]).name} overlap by {o_:.1f} mm3 on the plate = they print as ONE piece (overlap_ok=1 only when that is wanted)")
NS = 'unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"'
objects = f'<?xml version="1.0" encoding="UTF-8"?>\n<model {NS} requiredextensions="p"><metadata name="BambuStudio:3mfVersion">1</metadata><resources>' + "".join(obj) + "</resources><build/></model>"
res = build = conf = inst = ""
for n, (g, L) in enumerate(groups.items()):
    k += 1; res += f'<object id="{k}" p:UUID="{uuid.uuid4()}" type="model"><components>' + "".join(f'<component p:path="/3D/Objects/object_1.model" objectid="{i}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>' for i, *_ in L) + "</components></object>"
    build += f'<item objectid="{k}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 {CEN} {CEN} 0" printable="1"/>'
    conf += f'<object id="{k}"><metadata key="name" value="{L[0][2].split("_")[0]}"/><metadata key="extruder" value="{L[0][1]}"/>' + "".join(f'<metadata key="{q.split(".", 1)[1]}" value="{v}"/>' for q, v in OBJ.items() if q.split(".")[0] == f"obj{n + 1}") + "".join(f'<part id="{i}" subtype="{SUB.get(e,"normal_part")}"><metadata key="name" value="{nm}"/><metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/><metadata key="extruder" value="{1 if e in SUB else e}"/>' + "".join(f'<metadata key="{q.split(".", 1)[1]}" value="{v}"/>' for q, v in PART.items() if q.split(".")[0] == f"part{i}") + f'<mesh_stat face_count="{c}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/></part>' for i, e, nm, c in L) + "</object>\n"
    inst += f'<model_instance><metadata key="object_id" value="{k}"/><metadata key="instance_id" value="0"/><metadata key="identify_id" value="{100 + n}"/></model_instance>'
head = Z.read("3D/3dmodel.model").decode(); head = head[:head.index("<resources>")]; model = head + f"<resources>{res}</resources><build p:UUID=\"{uuid.uuid4()}\">{build}</build></model>"
ms = Z.read("Metadata/model_settings.config").decode(); plate = re.sub(r"<model_instance>.*</model_instance>", inst, ms[ms.index("<plate>"):ms.index("</plate>") + 8], flags=re.S); ms = f'<?xml version="1.0" encoding="UTF-8"?>\n<config>\n{conf}{plate}\n</config>'
c = json.loads(Z.read("Metadata/project_settings.config")); d = c["different_settings_to_system"]
FL = SET.pop("flush", None)      # flush=0,150,...  purge volumes mm3, rows = from, columns = to
if FL: c["flush_volumes_matrix"] = FL.split(",")
for q in list(SET):
    if q.startswith("colour"): c["filament_colour"][int(q[6:]) - 1] = SET.pop(q)      # colour3=#C8241C
for q in list(SET):      # filament3.filament_max_volumetric_speed=7.2  a filament setting of one colour (list entry), e.g. the speed limit on the spool's label
    if re.match(r"filament\d+\.", q): i_, nm = q.split(".", 1); L_ = list(c[nm]); L_[int(i_[8:]) - 1] = SET.pop(q); c[nm] = L_; k_ = int(i_[8:]) + 0; d[k_] = ";".join(sorted(set(filter(None, d[k_].split(";"))) | {nm})) if len(d) > k_ else d
for q, v in SET.items(): c[q] = [v] * len(c[q]) if isinstance(c.get(q), list) else v
d[0] = ";".join(sorted(set(filter(None, d[0].split(";"))) | set(SET)))
work.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as o:
    for n in Z.namelist():
        if n in ("[Content_Types].xml", "_rels/.rels") or n.endswith(".png"): o.writestr(n, Z.read(n))
    o.writestr("3D/_rels/3dmodel.model.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/Objects/object_1.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    o.writestr("3D/3dmodel.model", model); o.writestr("3D/Objects/object_1.model", objects); o.writestr("Metadata/model_settings.config", ms); [o.writestr("Metadata/layer_config_ranges.xml", '<?xml version="1.0" encoding="utf-8"?>\n<objects><object id="1"><range min_z="0" max_z="%s"><option opt_key="extruder">0</option><option opt_key="layer_height">%s</option><option opt_key="%s">%s</option></range></object></objects>' % ((z_ := LOW.split(":"))[0], c["layer_height"], z_[1], z_[2])) for _ in [0] if LOW]; o.writestr("Metadata/project_settings.config", json.dumps(c, indent=4))
if PAUSE:
    U1 = EXE != BAMBU; stops = PAUSE if U1 else [[h, '1'] for h in dict.fromkeys(q[0] for q in PAUSE)]
    with zipfile.ZipFile(out, "a", zipfile.ZIP_DEFLATED) as o: o.writestr("Metadata/custom_gcode_per_layer.xml", '<?xml version="1.0" encoding="utf-8"?>\n<custom_gcodes_per_layer>\n<plate>\n<plate_info id="1"/>\n' + "".join(f'<layer top_z="{float(h):.6f}" type="1" extruder="{e}" color="" extra="" gcode="{"M600" if U1 else "M400 U1"}"/>\n' for h, e in stops) + '<mode value="MultiAsSingle"/>\n</plate>\n</custom_gcodes_per_layer>\n')
def stops_of(t):
    """every stop in the G-code: height of the layer it stands in front of, and the filament that is in the hotend there (never change THAT spool on the A1)"""
    z = tool = None; q = []
    for l in t.splitlines():
        if l.startswith(("; Z_HEIGHT:", ";Z:")): z = l.split(":")[1].strip()
        elif re.match(r"M620 S\d+A|T[0-3]\b", l): tool = int(re.findall(r"\d+", l)[0]) + 1
        elif l.startswith(("M400 U1", "M600", "; PAUSE_PRINTING")): q.append((l.split(";")[0].strip() or l.strip(), "layer z " + str(z), "filament in the hotend " + str(tool)))
    return q
shutil.copy(out, work / "deliver.3mf"); (work / "re").mkdir(exist_ok=True)
r = subprocess.run([EXE, "--debug", "2", "--slice", "0", "--outputdir", "re", "deliver.3mf"], cwd=work, capture_output=True, text=True, errors="ignore")
if EXE != BAMBU:
    gs = list((work / "re").glob("*.gcode"))
    if not gs: sys.exit(f"SLICE FAILED code {r.returncode}: {(r.stdout + r.stderr)[-600:]}")
    t = gs[0].read_text(errors="ignore"); print(out.name, "U1:", *re.findall(r"^; (?:estimated printing time \(normal mode\)|filament used \[g\]|total filament change|total filament used \[g\])[^\n]*", t, re.M), "| head changes", len(re.findall(r"^T[0-3]\b", t, re.M)), "| stops", stops_of(t)); sys.exit(0)
j = work / "re" / "result.json"
if not j.exists(): sys.exit(f"SLICE FAILED code {r.returncode}: {(r.stdout + r.stderr)[-600:]}")
q = json.load(open(j)); pl = q["sliced_plates"][0]; g = (work / "re" / "plate_1.gcode").read_text(errors="ignore")
print(f"{out.name}: {q['error_string']} warning {pl.get('warning_message')!r} {pl['total_predication'] / 60:.0f} min, grams {[(x['id'], round(x['total_used_g'], 1)) for x in pl['filaments']]}, colour changes {len(re.findall(r'^M620 S[0-9]+A', g, re.M))}, {out.stat().st_size / 1e6:.1f} MB")
if PAUSE: print("stops", stops_of(g))
