"""set_tower_back.py IN.3mf OUT.3mf [--x 28] [--y 188] [--brim 10] [--cone 20] [--wall N]
Owner rule 2026-12-27 ("I said to keep tower behind", also 2026-12-20): U1 prime tower BEHIND the figure, never at the front. Owner 2026-12-30 (photo, back LEFT corner circled, "put in there i marked"): in the back left corner.
Default place: tower X 18-74, Y 178-232 with its brim: 17 mm further from the tool docks than the beach couple's tower (Y up to 248.8) that came with 2 failed head
parks.  The left place (x 15 y 150) was used for every print from 21 to 26 Dec; there the saint's tower came off the plate and slid ~25 mm.
--wall N = the spool that prints the tower's thin outside wall on ALL layers (take the one used on nearly every layer, mostly skin; see scripts/qa/tower_wall.py).
A deep (tilted) figure may reach into Y > 170: look at scripts/qa/plate_map.py (overlap must be 0) and move the FIGURE forward, not the tower.
Then: python scripts/check_ready.py OUT --expect ... and scripts/qa/plate_map.py on the slice."""
import sys, json, zipfile, argparse, re

ap = argparse.ArgumentParser()
ap.add_argument("inp", nargs="?"); ap.add_argument("out", nargs="?")
ap.add_argument("--x", type=float, default=28.0); ap.add_argument("--y", type=float, default=188.0)
ap.add_argument("--brim", type=float, default=10.0); ap.add_argument("--cone", type=float, default=20.0)
ap.add_argument("--wall", type=int, default=0, help="spool number (1-4) for the whole outside wall of the tower")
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
if a.wall: cfg["wipe_tower_filament"] = str(a.wall)
for k in ("wipe_tower_x", "wipe_tower_y", "prime_tower_brim_width", "wipe_tower_cone_angle") + (("wipe_tower_filament",) if a.wall else ()):
    if k not in keys: keys.append(k)
d[0] = ";".join(keys); cfg["different_settings_to_system"] = d
with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zin.infolist():
        data = zin.read(it.filename)
        if it.filename == "Metadata/project_settings.config": data = json.dumps(cfg, indent=4).encode()
        zo.writestr(it, data)
print(f"{a.out}: tower x {x:g} y {a.y:g}, brim {a.brim:g}, cone {a.cone:g}")
