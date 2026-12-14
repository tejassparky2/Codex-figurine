"""edit zones for qa_az --edit-zones from the actual label changes A -> B (whole npz; faces matched by nearest centroid,
so cut-split meshes compare): clusters of changed faces (0.4 mm link) -> "x,y,z,r;..." in PART coords (z - ZSHIFT),
r = cluster extent + PAD.  usage: qa/edit_zones_gen.py A.npz B.npz OUT.json [PAD 0.4] [ZSHIFT 1.0]"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
A, B = np.load(sys.argv[1]), np.load(sys.argv[2]); OUT = sys.argv[3]
PAD = float(sys.argv[4]) if len(sys.argv) > 4 else 0.4; ZS = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
ca = A["v"][A["f"]].mean(1); cb = B["v"][B["f"]].mean(1)
d, j = cKDTree(ca).query(cb)
ch = B["l"] != A["l"][j]
out = {"_doc": f"from {sys.argv[1]} -> {sys.argv[2]} (part coords = whole z - {ZS}; r = extent + {PAD})"}
for who, pid in (("groom", 0), ("bride", 1)):
    m = ch & (B["person"] == pid); P = cb[m]
    if not len(P):
        out[who] = ""; continue
    pr = cKDTree(P).query_pairs(0.4, output_type="ndarray")
    g = coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(len(P), len(P)))
    n, lab = connected_components(g, directed=False); zs = []
    for k in range(n):
        Q = P[lab == k]; c = Q.mean(0); r = float(np.linalg.norm(Q - c, axis=1).max()) + PAD
        zs.append(f"{c[0]:.2f},{c[1]:.2f},{c[2] - ZS:.2f},{r:.2f}")
    out[who] = ";".join(zs); print(who, len(zs), "zones")
json.dump(out, open(OUT, "w"), indent=1)
