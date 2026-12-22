"""set_tower_back.py IN.3mf OUT.3mf [--x 15] [--y 150] [--brim 8] [--cone 20]
Owner rule 2026-12-21 ("Yes move tower left on all three"): U1 prime tower on the LEFT side, x 15 y 150, clear of the tool docks (a tower at the back
came with 2 failed head parks), never at the front (kick girl tower fell), wide base (brim 8 mm, cone angle 20). The name is from the older rule. Copies the project, sets
wipe_tower_x / wipe_tower_y / prime_tower_brim_width / wipe_tower_cone_angle and lists them in
different_settings_to_system[0] so Orca keeps them. Nothing else changes.
Then: python scripts/check_ready.py OUT --expect ... and python scripts/set_tower_back.py --check OUT.gcode to see
the tower box vs the model box in the slice (they must not overlap; scripts/qa/plate_map.py draws it)."""
import sys, json, zipfile, argparse, re

ap = argparse.ArgumentParser()
ap.add_argument("inp", nargs="?"); ap.add_argument("out", nargs="?")
ap.add_argument("--x", type=float, default=15.0); ap.add_argument("--y", type=float, default=150.0)
ap.add_argument("--brim", type=float, default=8.0); ap.add_argument("--cone", type=float, default=20.0)
ap.add_argument("--check", help="sliced G-code: print tower box vs model box")
a = ap.parse_args()

if a.check:
    typ = None; T = [9e9, 9e9, -9e9, -9e9]; M = [9e9, 9e9, -9e9, -9e9]; x = y = 0.0
    for ln in open(a.check, errors="ignore"):
        if ln.startswith(";TYPE:"): typ = ln[6:].strip(); continue
        if ln.startswith("G1") and " E" in ln:
            m = dict((k, float(v)) for k, v in re.findall(r"([XYE])([-\d.]+)", ln.split(";")[0]))
            x, y = m.get("X", x), m.get("Y", y)
            if m.get("E", 0) <= 0: continue
            B = T if typ == "Prime tower" else M
            B[0], B[1], B[2], B[3] = min(B[0], x), min(B[1], y), max(B[2], x), max(B[3], y)
        elif ln.startswith(("G1", "G0")):
            m = dict((k, float(v)) for k, v in re.findall(r"([XY])([-\d.]+)", ln.split(";")[0])); x, y = m.get("X", x), m.get("Y", y)
    print("tower X %.1f-%.1f Y %.1f-%.1f" % (T[0], T[2], T[1], T[3]))
    print("model X %.1f-%.1f Y %.1f-%.1f (incl. supports, brim, skirt)" % (M[0], M[2], M[1], M[3]))
    ok = T[1] >= M[3] - 1.0 or (T[0] > M[2] or T[2] < M[0])
    print("tower behind / beside the model:", "YES" if ok else "NO - overlaps in Y and X")
    sys.exit(0 if ok else 1)

zin = zipfile.ZipFile(a.inp)
cfg = json.loads(zin.read("Metadata/project_settings.config"))
x = a.x if a.x is not None else float(cfg["wipe_tower_x"][0])
cfg["wipe_tower_x"] = [f"{x:g}"]; cfg["wipe_tower_y"] = [f"{a.y:g}"]
cfg["prime_tower_brim_width"] = f"{a.brim:g}"; cfg["wipe_tower_cone_angle"] = f"{a.cone:g}"
d = cfg.get("different_settings_to_system", [""])
keys = [k for k in d[0].split(";") if k]
for k in ("wipe_tower_x", "wipe_tower_y", "prime_tower_brim_width", "wipe_tower_cone_angle"):
    if k not in keys: keys.append(k)
d[0] = ";".join(keys); cfg["different_settings_to_system"] = d
with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zin.infolist():
        data = zin.read(it.filename)
        if it.filename == "Metadata/project_settings.config": data = json.dumps(cfg, indent=4).encode()
        zo.writestr(it, data)
print(f"{a.out}: tower x {x:g} y {a.y:g}, brim {a.brim:g}, cone {a.cone:g}")
