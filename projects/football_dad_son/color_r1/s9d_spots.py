"""color_r1 s9d: the four boy-hairline pieces hair_edge_score still flags after s8/s9 (2 slivers 0.32 / 0.36 mm2 at
w 0.20-0.23 mm, 2 black specks 0.32 / 0.43 mm2): each flagged point's same-colour component (only if < 0.6 mm2) takes
the colour it shares the longest border with.  Points come from the hair_edge report (turned frame).
usage: s9d_spots.py in.npz report.json person out.npz"""
import sys, json
sys.path.insert(0, "scripts")
import numpy as np, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
z = dict(np.load(sys.argv[1])); rep = json.load(open(sys.argv[2])); pid = sys.argv[3]
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
prot = z["protect"].astype(bool)
c = V[F].mean(1); _, A = meshops.face_normals_areas(V, F); fa, fb, ev = meshops.face_adjacency(F, len(V))
el = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
same = L[fa] == L[fb]
n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))),
                               directed=False)
ar = np.bincount(comp, A, n)
spots = [s for m in rep["models"] for h, hd in m["heads"].items() if h == pid for s in hd["spots"]
         if s["kind"] in ("sliver", "speck")]
tree = cKDTree(c); done = []
for s in spots:
    _, j = tree.query(s["at"]); k = comp[j]
    if ar[k] >= 0.6 or prot[comp == k].any():
        done.append({"at": s["at"], "skipped": round(float(ar[k]), 3)}); continue
    q = comp == k
    bd = (q[fa] ^ q[fb])
    other = np.where(q[fa[bd]], L[fb[bd]], L[fa[bd]])
    w = np.bincount(other, el[bd], 8); new = int(np.argmax(w))
    L[q] = new
    done.append({"at": s["at"], "kind": s["kind"], "mm2": round(float(ar[k]), 3), "to": new})
z["l"] = L.astype(np.uint8); np.savez(sys.argv[4], **z)
print(json.dumps(done))
