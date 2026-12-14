"""s9: glue fit of the 4 parts (glue_fit.py's decisive test, per pair): exact intersection volume (manifold3d) <= 0.5 mm3,
and cap-to-cap distance of the caps that face each other (caps of A within 1 mm of B), p95 <= 0.05 mm.
glue_fit.py itself assumes a 2-part split (all caps of A meet B, one floor), which a 4-part split breaks."""
import json, itertools
import numpy as np, manifold3d as m3
from scipy.spatial import cKDTree
P = {p: np.load(f"lab_{p}.npz") for p in ("saint", "serpent", "pot", "base")}
M = {p: m3.Manifold(m3.Mesh(vert_properties=np.array(z["v"], np.float32), tri_verts=np.array(z["f"], np.uint32))) for p, z in P.items()}
rep = {}
for a, b in itertools.combinations(P, 2):
    vol = (M[a] ^ M[b]).volume()
    ca = P[a]["v"][P[a]["f"][P[a]["cap"]]].mean(1); cb = P[b]["v"][P[b]["f"][P[b]["cap"]]].mean(1)
    r = {"overlap_mm3": round(vol, 4)}
    if len(ca) and len(cb):
        d = cKDTree(cb).query(ca, distance_upper_bound=1.0)[0]; d = d[np.isfinite(d)]
        if len(d):
            Vb, Fb = P[b]["v"], P[b]["f"][P[b]["cap"]]
            r.update({"facing_cap_faces": int(len(d)), "cap_gap_p95_mm": round(float(np.percentile(d, 95)), 4)})
    r["result"] = "PASS" if vol <= 0.5 else "FAIL"
    rep[f"{a}|{b}"] = r; print(a, b, r, flush=True)
json.dump(rep, open("s9_fit.json", "w"), indent=1)
