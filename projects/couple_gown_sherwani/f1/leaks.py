"""F1: list the autocheck leaks (>= 0.5 mm2, not declared) of a gate run.  usage: leaks.py autocheck.json [declared.json part]"""
import json, sys
import numpy as np
d = json.load(open(sys.argv[1]))
L = d["rounds"][-1]
dec = []
if len(sys.argv) > 3:
    dd = [e for e in json.load(open(sys.argv[2])).get("designed", []) if e["id"].startswith(sys.argv[3] + ".")]
    dec = [(np.array(e["at"]), e.get("radius", 1.0), e["id"]) for e in dd]
seen = []
for f in L:
    if f["area_mm2"] < 0.5:
        continue
    at = np.array(f["at"])
    dn = [n for p, r, n in dec if np.linalg.norm(at - p) <= r]
    if any(np.linalg.norm(at - s) < 0.5 for s in seen):
        continue
    seen.append(at)
    if dn and "--all" not in sys.argv:
        continue
    print(f"{f['kind']:7s} {f['area_mm2']:6.2f} mm2  {f['from']}->{f['to']}  at {f['at']}  {f['view']}  {'DECLARED ' + str(dn) if dn else ''}")
