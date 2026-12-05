"""findings in B not within 0.6 mm of a same-kind finding in A; clustered at 1.5 mm."""
import json, sys, numpy as np
a, b, part = sys.argv[1], sys.argv[2], sys.argv[3]
A = json.load(open(f"{a}/ac_{part}.json"))["rounds"][0]; B = json.load(open(f"{b}/ac_{part}.json"))["rounds"][0]
PA = np.array([f["at"] for f in A])
new = [f for f in B if not ((np.linalg.norm(PA - f["at"], axis=1) < 0.6) & np.array([g["kind"] == f["kind"] for g in A])).any()]
cl = []
for f in sorted(new, key=lambda f: -f["area_mm2"]):
    for c in cl:
        if np.linalg.norm(np.array(c[0]["at"]) - f["at"]) < 1.5: c.append(f); break
    else: cl.append([f])
for c in cl:
    print([round(x, 2) for x in c[0]["at"]], len(c), round(sum(f["area_mm2"] for f in c), 3), "max", round(c[0]["area_mm2"], 3),
          sorted(set((f["kind"][0], f["from"], f["to"]) for f in c)))
