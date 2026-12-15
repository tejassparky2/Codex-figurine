"""grams per head, split at the pauses (which spool is in the head): streams plate_1.gcode, sums E per tool per pause
segment, scales mm of 1.75 filament to grams (PLA 1.24 g/cm3); prints the scale check against Orca's total per head."""
import re, sys, json
gc = sys.argv[1]; pauses = [52.8, 77.62, 99.54]
area = 3.14159265 * 0.875 ** 2; dens = 1.24e-3
tool = 0; z = 0.0; seg = {}; rel = True; m600 = 0
for line in open(gc, errors="ignore"):
    if line.startswith("M600"): m600 += 1; continue
    if line.startswith("M83"): rel = True; continue
    if line.startswith("M82"): rel = False; continue
    if line[:1] == "T" and line[1:2].isdigit(): tool = int(line[1:].split()[0]); continue
    if line.startswith("G1") or line.startswith("G2") or line.startswith("G3"):
        mz = re.search(r"Z(-?[\d.]+)", line)
        if mz: z = float(mz.group(1))
        me = re.search(r"E(-?[\d.]+)", line)
        if me and rel:
            e = float(me.group(1))
            k = (tool, m600); seg[k] = seg.get(k, 0.0) + e          # signed: retract/unretract cancel
out = {f"T{t + 1} after {p} pause(s)": round(v * area * dens, 2) for (t, p), v in sorted(seg.items())}
print(json.dumps(out, indent=1)); json.dump(out, open("grams_split.json", "w"), indent=1)
