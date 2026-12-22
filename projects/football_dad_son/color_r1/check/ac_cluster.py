"""cluster autocheck findings (turned frame) into spots; print intake-frame centres.  usage: ac_cluster.py report.json"""
import json, sys, numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
R = json.load(open(sys.argv[1]))["rounds"][-1]
P = np.array([f["at"] for f in R]); t = np.radians(-15); c, s = np.cos(t), np.sin(t)
Rz = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]); Pi = P @ Rz.T
cl = fcluster(linkage(Pi, "single"), 2.5, "distance") if len(P) > 1 else np.ones(1, int)
N = "skin black white blue orange".split()
rows = []
for k in np.unique(cl):
    m = np.flatnonzero(cl == k); kinds = {}
    for i in m:
        f = R[i]; key = f"{f['kind']} {N[f['from']] if isinstance(f.get('from'), int) else f.get('from')}>{N[f['to']] if isinstance(f.get('to'), int) else f.get('to')}"
        kinds[key] = kinds.get(key, 0) + 1
    a = sum(R[i].get("area_mm2", 0) or 0 for i in m)
    rows.append((len(m), Pi[m].mean(0).round(1).tolist(), Pi[m].min(0).round(1).tolist(), Pi[m].max(0).round(1).tolist(), round(a, 3), kinds))
rows.sort(key=lambda r: -r[0])
for r in rows:
    print(r)
