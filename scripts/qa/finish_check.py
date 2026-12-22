"""finish_check.py plate_1.gcode [more.gcode ...] [--z Z0,Z1] : how rough will the SEEN surface be?  Bambu and Orca G-code.
Counts, in the wall lines: scraps (pieces shorter than --short mm: each one is a start blob + a stop blob), hair-thin lines (< 0.30 mm wide, from "detect
thin walls"), colour changes, fan and pressure settings.  Compare two slices of the same model, or the A1 file with the U1 file.
Why: owner 2026-12-22 "for some reason a1 made bad finish on this man print" - ragged black round the glasses, dots at the irises.
"""
import argparse, re
import numpy as np
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("g", nargs="+"); ap.add_argument("--z", default="0,999"); ap.add_argument("--short", type=float, default=2.0); a = ap.parse_args()
Z0, Z1 = map(float, a.z.split(",")); num = re.compile(r"([XYZE])(-?\d*\.?\d+)")
KEYS = ("detect_thin_wall", "wall_generator", "fan_min_speed", "fan_max_speed", "overhang_fan_speed", "enable_pressure_advance", "pressure_advance", "retraction_length", "outer_wall_speed", "small_perimeter_speed", "filament_flow_ratio", "nozzle_temperature", "slow_down_layer_time")
for g in a.g:
    x = y = z = 0.; feat = ""; wid = .42; tool = 0; cur = 0.; paths = []; pw = 0.; changes = 0; cfg = {}; rel = True; last = 0.
    def end():
        global cur, pw
        if cur > .05: paths.append((tool, z, cur, pw / cur, feat))
        cur = pw = 0.
    for ln in open(g, errors="ignore"):
        c = ln[0]
        if c == "G" and ln[1] in "0123" and ln[2] == " ":
            nx, ny, e = x, y, None
            for k, v in num.findall(ln.split(";")[0]):
                v = float(v)
                if k == "X": nx = v
                elif k == "Y": ny = v
                elif k == "Z": z = v
                else: e = v
            de = 0 if e is None else e if rel else e - last
            if e is not None: last = e
            d = ((nx - x) ** 2 + (ny - y) ** 2) ** .5; x, y = nx, ny
            if de > 0 and d > 0: cur += d; pw += d * wid
            elif d > 0 or de < 0: end()
        elif c == ";":
            if ln.startswith("; FEATURE: ") or ln.startswith(";TYPE:"): end(); feat = ln.split(":", 1)[1].strip().lower()
            elif ln.startswith("; LINE_WIDTH: ") or ln.startswith(";WIDTH:"): wid = float(ln.split(":")[1])
            elif " = " in ln and ln[2:].split(" = ")[0] in KEYS: cfg[ln[2:].split(" = ")[0]] = ln.split(" = ", 1)[1].strip()[:24]
        elif c == "M" and ln.startswith("M82"): rel = False
        elif c == "M" and ln.startswith("M83"): rel = True
        elif c == "T" and ln[1:2].isdigit():
            t = int(re.match(r"T(\d+)", ln).group(1))
            if t < 16 and t != tool: end(); tool = t; changes += 1
    w = [p for p in paths if "outer wall" in p[4] or "overhang wall" in p[4] or "thin" in p[4]]; w = [p for p in w if Z0 <= p[1] <= Z1]
    print(f"{g}\n   colour changes {changes}; outer wall pieces {len(w)}")
    for t in sorted({p[0] for p in w}):
        q = [p for p in w if p[0] == t]; L = np.array([p[2] for p in q]); W = np.array([p[3] for p in q]); n = len({round(p[1], 2) for p in q})
        print(f"   spool {t + 1}: {len(q):6d} pieces on {n} layers, scraps < {a.short:g} mm {int((L < a.short).sum()):6d} ({(L < a.short).sum() / max(n, 1):.1f} a layer), hair-thin lines {int((W < .30).sum()):6d} = {L[W < .30].sum() / 1000:.2f} m of {L.sum() / 1000:.1f} m")
    print("   " + ", ".join(f"{k} {v}" for k, v in cfg.items()))
