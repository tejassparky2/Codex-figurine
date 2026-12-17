"""grams_by_spool.py plate_1.gcode "T1 spool,T2 spool,T3 spool,T4 spool" [--swap HEAD:spool ...] [--json OUT]

Filament used per SPOOL (not per head): a head that changes colour at a pause counts for both spools.  For the filament stock on
the website (owner 2026-12-17).  --swap gives the pauses in print order (1st swap = after the 1st M600, ...).
Orca's "filament used [g]" per head includes purge and tower; the per-segment split is scaled to that total."""
import argparse, json, re, sys
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gcode"); ap.add_argument("spools"); ap.add_argument("--swap", nargs="*", default=[]); ap.add_argument("--json")
    a = ap.parse_args(); heads = [s.strip() for s in a.spools.split(",")]; swaps = [(int(s.split(":")[0]) - 1, s.split(":", 1)[1].strip()) for s in a.swap]
    seg, tool, n, rel, total, last = {}, 0, 0, True, None, 0.0; num = re.compile(r"E(-?\d*\.?\d+)")
    for line in open(a.gcode, errors="ignore"):
        c = line[:1]
        if c == "G":
            if line[1:3] in ("1 ", "2 ", "3 "):
                m = num.search(line.split(";")[0])
                if m:
                    e = float(m.group(1)); d = e if rel else e - last; last = e; seg[tool, n] = seg.get((tool, n), 0.0) + d
            elif line.startswith("G92") and "E" in line: last = 0.0
        elif c == "T" and line[1:2].isdigit(): tool = int(re.match(r"T(\d+)", line).group(1))
        elif line.startswith("M600"): n += 1
        elif line.startswith("M83"): rel = True
        elif line.startswith("M82"): rel = False
        elif line.startswith("; filament used [g] ="): total = [float(x) for x in line.split("=")[1].split(",")]
    if n != len(swaps): sys.exit(f"FAIL: {n} pauses (M600) in the G-code, {len(swaps)} --swap given")
    out = {}
    for t, g in enumerate(total):
        if g <= 0: continue
        mm = {k: max(seg.get((t, k), 0.0), 0.0) for k in range(n + 1)}; s = sum(mm.values()); assert s > 0, f"head {t + 1}: {g} g but no extrusion found"
        for k, v in mm.items():
            sp = heads[t]
            for h, name in swaps[:k]: sp = name if h == t else sp
            if v > 0: out[sp] = out.get(sp, 0.0) + g * v / s
    out = {k: round(v, 1) for k, v in sorted(out.items(), key=lambda x: -x[1]) if v >= .05}; print(json.dumps(out), "total", round(sum(total), 1))
    if a.json: json.dump(out, open(a.json, "w"), indent=1)
main()
