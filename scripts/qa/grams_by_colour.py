"""grams_by_colour.py plate_1.gcode --start "Light Beige,Black,Royal Blue,Yellow" [--swap 1:"Simply Silver" --swap 2:Apricot ...] --grams 30.4,72.3,67.0,43.8 : grams of every SPOOL, pauses counted (JSON for publish_file.py --grams).
--swap in the order of the pauses, head:new colour; --grams = the slicer's grams per head (check_ready prints them).  Never guess the split of a head that changes its spool. (2026-12-23)"""
import argparse, collections, json
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("gcode"); ap.add_argument("--start", required=True); ap.add_argument("--swap", action="append", default=[]); ap.add_argument("--grams", required=True); a = ap.parse_args()
now = dict(enumerate(a.start.split(","))); sw = [(int(q.split(":")[0]) - 1, q.split(":")[1]) for q in a.swap]; e = collections.Counter(); per = collections.Counter(); T = 0; k = 0
for l in open(a.gcode, encoding="utf-8", errors="ignore"):
    if l[0] == "T" and l[1:2].isdigit(): T = int(l[1])
    elif l.startswith("M600"): now[sw[k][0]] = sw[k][1]; k += 1
    elif l[0] == "G" and l[1:2] in "0123" and l[2:3] == " ":
        i = l.find(" E")
        if i > 0:
            try: x = float(l[i + 2:].split()[0].split(";")[0])
            except ValueError: continue
            e[(T, now[T])] += x; per[T] += x
assert k == len(sw), f"{k} pauses in the G-code, {len(sw)} swaps given"; g = [float(x) for x in a.grams.split(",")]; o = collections.Counter()
for (t, c), x in e.items(): o[c] += x / per[t] * g[t]
print(json.dumps({c: round(v, 1) for c, v in o.items()}))
