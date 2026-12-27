"""Give the colours of a finished U1 file other spool places, nothing else (owner 2026-12-27: "Why saying to remove balck when it's already there").
  swap_places.py IN.3mf OUT.3mf 2=4 4=2       old place = new place (the places that change; parts files, no painted colours)
Changes: part / object extruder, colour list, purge table, the places written at the pauses.  Slice again and run check_ready.py afterwards."""
import json, re, sys, zipfile
src, out = sys.argv[1:3]; mp = {int(a): int(b) for a, b in (q.split("=") for q in sys.argv[3:])}; z = zipfile.ZipFile(src); c = json.loads(z.read("Metadata/project_settings.config")); n = len(c["filament_colour"]); mp = {i: mp.get(i, i) for i in range(1, n + 1)}
assert sorted(mp.values()) == list(range(1, n + 1)), "two colours on one place"
if any(b"paint_color=" in z.read(k) for k in z.namelist() if k.endswith(".model")): raise SystemExit("painted colours: this tool moves whole parts only")
inv = {b: a for a, b in mp.items()}; perm = [inv[i] - 1 for i in range(1, n + 1)]
for k, v in c.items():
    if isinstance(v, list) and len(v) == n and (k.startswith("filament_") or len(set(map(str, v))) > 1) and k != "printable_area": c[k] = [v[i] for i in perm]
m = c["flush_volumes_matrix"]; b = len(m) // (n * n); c["flush_volumes_matrix"] = [m[q * n * n + i * n + j] for q in range(b) for i in perm for j in perm]
for k in ("wall_filament", "sparse_infill_filament", "solid_infill_filament", "wipe_tower_filament", "support_filament", "support_interface_filament"):
    if int(c.get(k) or 0) > 0: c[k] = str(mp[int(c[k])])
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as o:
    for i in z.infolist():
        d = z.read(i)
        if i.filename == "Metadata/project_settings.config": d = json.dumps(c, indent=4, ensure_ascii=False).encode()
        if i.filename == "Metadata/model_settings.config": d = re.sub(r'(key="extruder" value=")(\d+)"', lambda q: f'{q[1]}{mp[int(q[2])] if int(q[2]) else 0}"', d.decode()).encode()
        if i.filename == "Metadata/custom_gcode_per_layer.xml": d = re.sub(r'(extruder=")(\d+)"', lambda q: f'{q[1]}{mp[int(q[2])]}"', d.decode()).encode()
        o.writestr(i, d)
print("places now:", {i + 1: h for i, h in enumerate(c["filament_colour"])})
