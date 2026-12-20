"""line_check.py FILE.gcode [--from Z0] [--to Z1] [--jump 1.6] [--3mf READY.3mf]
Owner 2026-12-20 ("Please don't do lines like this check everything before giving to me"): finds the slicer causes of a
visible horizontal line on the printed surface, before a file is sent.

Checks:
 1 (with --3mf) modifier parts that change WALL settings (wall_loops, outer/inner wall speeds, seam): the outer wall
   splits where the box face cuts the surface -> a seam line (kick girl neck + forearm, 2026-12-20). FAIL.
 2 (only with --speed; owner 2026-12-20: "Nothing on speed", same speeds printed clean before) per layer and per tool: median OUTER-WALL speed. A layer band whose speed differs from the layers just below and
   above by more than --jump x prints a different gloss / width = a line (mala bust 2026-12-11: layers 68.20-68.52 mm
   at ~170 mm/s between ~55 mm/s layers, exactly where the owner saw a line under the ear).
 4 COLD FIRST USE: a toolhead first used mid-print heats from cold (preheat_time 30 s) while the part waits, then purges:
   one layer cools longer (mala bust 2026-12-11: black head first used at z 68.2 = the nape-hair
   bottom, where the line was; BUT bride bust T3 49.48 and kurta boy T3 89.48 also cold-started and printed clean: NOT proven, note only).
   fix = Orca preheat_time long enough (e.g. 120 s) or start that colour lower, then re-check.
 3 per layer: pauses (M600 / PAUSE) and dwells (G4) longer than 5 s, listed with their height.
Exit 1 when anything fails. CHECK 2 IS NOISY on the current template (outer wall 200 mm/s with overhang steps 60/30/10: speed swings on many layers of every print); use it to compare settings, not as a gate yet. Check 1 is the gate. Prints one row per suspect band: z range, tool, speed in band vs around."""
import sys, re, math, argparse, zipfile, statistics as st

ap = argparse.ArgumentParser()
ap.add_argument("gcode"); ap.add_argument("--from", dest="z0", type=float, default=0.0)
ap.add_argument("--to", dest="z1", type=float, default=1e9); ap.add_argument("--jump", type=float, default=1.6)
ap.add_argument("--speed", action="store_true"); ap.add_argument("--cold-from", type=float, default=3.0)
ap.add_argument("--3mf", dest="tmf"); ap.add_argument("--min-pts", type=int, default=20)
a = ap.parse_args()
bad = 0

if a.tmf:
    s = zipfile.ZipFile(a.tmf).read("Metadata/model_settings.config").decode()
    WALL = ("wall_loops", "outer_wall_speed", "inner_wall_speed", "seam_position", "outer_wall_line_width",
            "wall_generator", "only_one_wall_top")
    for m in re.finditer(r'<part id="(\d+)" subtype="modifier_part">(.*?)</part>', s, re.S):
        kv = dict(re.findall(r'key="(\w+)" value="([^"]*)"', m.group(2)))
        hit = [k for k in kv if k in WALL]
        if hit:
            bad += 1; print(f"FAIL modifier '{kv.get('name', m.group(1))}' changes {hit}: seam line where the box cuts the surface; keep infill-only")
        else:
            print(f"ok   modifier '{kv.get('name', m.group(1))}' (no wall change)")

L = []; cur = None; F = 1000.0; typ = None; tool = "T?"; x = y = 0.0
for ln in open(a.gcode, errors="ignore"):
    if ln.startswith(";LAYER_CHANGE"):
        cur = {"z": 0.0, "sp": {}, "ev": []}; L.append(cur); continue
    if ln.startswith(";TYPE:"): typ = ln[6:].strip(); continue
    if re.match(r"^T\d", ln): tool = ln.split()[0]
    if cur is None: continue
    if ln.startswith(";Z:"): cur["z"] = float(ln[3:]); continue
    c = ln.split(";")[0].strip()
    if not c: continue
    if c[:2] in ("G0", "G1"):
        m = dict((k, float(v)) for k, v in re.findall(r"([XYFE])([-\d.]+)", c))
        if "F" in m: F = m["F"]
        nx, ny = m.get("X", x), m.get("Y", y); d = math.hypot(nx - x, ny - y); x, y = nx, ny
        if typ == "Outer wall" and m.get("E", 0) > 0 and d > 0.3: cur["sp"].setdefault(tool, []).append(F / 60)
    elif c.startswith(("M600", "PAUSE")): cur["ev"].append(c)
    elif c.startswith("G4"):
        m = re.search(r"([PS])([\d.]+)", c)
        if m and float(m.group(2)) / (1000 if m.group(1) == "P" else 1) > 5: cur["ev"].append(c)

for l in L:
    if a.z0 <= l["z"] <= a.z1 and l["ev"]: print(f"note z {l['z']:.2f}: {l['ev'][:3]} (pause/dwell: check the layer below is not on a face)")
first = {}; zz = 0.0; pre = None
for ln in open(a.gcode, errors="ignore"):
    if ln.startswith(";Z:"): zz = float(ln[3:])
    elif ln.startswith("; preheat_time ="): pre = ln.split("=")[1].strip()
    elif re.match(r"^T\d", ln) and ln.split()[0] not in first: first[ln.split()[0]] = zz
for t, z in sorted(first.items(), key=lambda q: q[1]):
    if z > a.cold_from:
        print(f"note cold first use {t} at z {z:.2f} mm (preheat_time {pre} s): part waits while it heats = a line at this height; raise preheat_time and re-slice")
    else: print(f"ok   {t} first used at z {z:.2f}")
tools = sorted({t for l in L for t in l["sp"]}) if a.speed else []
for t in tools:
    med = [st.median(l["sp"][t]) if len(l["sp"].get(t, [])) >= a.min_pts else None for l in L]
    i = 0; n = len(L)
    while i < n:
        if med[i] is None or not (a.z0 <= L[i]["z"] <= a.z1): i += 1; continue
        # base = median of the 6 valid layers below and 6 above (outside a band of up to 6 layers)
        for w in range(1, 7):
            if i + w > n: break
            band = [v for v in med[i:i + w] if v is not None]
            if len(band) < w: break
            lo = [v for v in med[max(0, i - 6):i] if v is not None]; hi = [v for v in med[i + w:i + w + 6] if v is not None]
            if len(lo) < 3 or len(hi) < 3: break
            b, bl, bh = st.median(band), st.median(lo), st.median(hi)
            r1, r2 = max(b, bl) / min(b, bl), max(b, bh) / min(b, bh)
            if r1 > a.jump and r2 > a.jump and (b > bl) == (b > bh):
                bad += 1
                print(f"FAIL line band z {L[i]['z']:.2f}-{L[i + w - 1]['z']:.2f} {t}: outer wall {b:.0f} mm/s vs {bl:.0f} below / {bh:.0f} above")
                i += w - 1; break
        i += 1
print("RESULT", "FAIL" if bad else "PASS", f"({bad} problems)")
sys.exit(1 if bad else 0)
