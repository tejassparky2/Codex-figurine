"""experiment: cluster ALL wrong_colour findings (single linkage, radius R) -> one score per cluster; recall on injected
faults vs clusters on the GOOD model inside the same zone, at several thresholds."""
import json, sys, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from scipy import sparse
D, name, zone = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
z = np.array(zone).reshape(3, 2)
def clusters(path, R):
    fs = json.load(open(path))["findings"]
    fs = [f for f in fs if not f.get("declared")]
    at = np.array([f["at"] for f in fs]); inz = ((at >= z[:, 0]) & (at <= z[:, 1])).all(1)
    fs = [f for f, k in zip(fs, inz) if k]; at = at[inz]
    pr = cKDTree(at).query_pairs(R, output_type="ndarray")
    n = len(fs)
    _, lab = connected_components(sparse.coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(n, n)), directed=False)
    out = []
    for c in range(lab.max() + 1):
        m = np.flatnonzero(lab == c)
        mm2 = sum(fs[i]["mm2"] for i in m); checks = {fs[i]["check"] for i in m}
        out.append(dict(at=at[m].mean(0), pts=at[m], n=len(m), mm2=mm2, checks=len(checks), pr=any(fs[i]["printable"] for i in m),
                        tooth=max([fs[i].get("tooth_mm") or 0 for i in m] + [0])))
    return out
truth = json.load(open(f"{D}/truth.json"))["classes"]
for R in (0.5, 0.8):
    good = clusters(f"{D}/wc_good/wrong_colour.json", R)
    print(f"R {R}: GOOD zone clusters {len(good)}; n>=3: {sum(c['n']>=3 for c in good)}, mm2>=0.5: {sum(c['mm2']>=0.5 for c in good)}, "
          f"mm2>=0.5&checks>=2: {sum(c['mm2']>=0.5 and c['checks']>=2 for c in good)}, mm2>=1: {sum(c['mm2']>=1 for c in good)}, pr: {sum(c['pr'] for c in good)}")
    for cls, e in truth.items():
        cl = clusters(f"{D}/wc_{cls}/wrong_colour.json", R)
        rows = []
        for f in e["faults"]:
            p = np.array(f["at"]); rad = f["radius"] + 0.3
            hit = [c for c in cl if (np.linalg.norm(c["pts"] - p, axis=1) <= rad).any()]
            rows.append((max([c["mm2"] for c in hit] + [0]), max([c["n"] for c in hit] + [0]), max([c["checks"] for c in hit] + [0])))
        r = np.array(rows)
        print(f"   {cls:8s} n {len(r)}  cluster mm2>=0.5: {(r[:,0]>=0.5).mean():.2f}  mm2>=1: {(r[:,0]>=1).mean():.2f}  "
              f"mm2>=0.5&checks>=2: {((r[:,0]>=0.5)&(r[:,2]>=2)).mean():.2f}  n>=3: {(r[:,1]>=3).mean():.2f}  | zone clusters {len(cl)}, mm2>=0.5&checks>=2: {sum(c['mm2']>=0.5 and c['checks']>=2 for c in cl)}")
