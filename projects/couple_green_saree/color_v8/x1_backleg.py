"""color_v8 x1: skin painted by the texture on the BACK of her saree, low (her calves at the back next to him; the joined
back view renders/final_joined.jpg shows a 389 mm2 skin strip between the saree and his dhoti; the art has the saree to
the ankles).  Rule: her skin components whose centroid is below ZMAX mm, area > AMIN mm2 and mean normal toward the back
(+y > NY) -> the majority label along their border (red / green, never skin).  Idempotent; in place allowed.
usage: x1_backleg.py in.npz out.npz   (the npz may be the whole couple with `person`, or her part alone)"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, v8, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ZMAX, AMIN, NY = 60.0, 10.0, 0.5
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
her = (z["person"].astype(int) == 1) if "person" in z else np.ones(len(F), bool)
fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
nrm, ar = meshops.face_normals_areas(V, F); c = V[F].mean(1)
sk = (L == v8.SKIN) & her; e = sk[fa] & sk[fb]
nc, cp = connected_components(coo_matrix((np.ones(e.sum()), (fa[e], fb[e])), shape=(len(F),) * 2), directed=False)
area = np.bincount(cp[sk], ar[sk], nc)
zc = np.bincount(cp[sk], ar[sk] * c[sk, 2], nc) / np.maximum(area, 1e-12)
ny = np.bincount(cp[sk], ar[sk] * nrm[sk, 1], nc) / np.maximum(area, 1e-12)
pick = np.flatnonzero((area > AMIN) & (zc < ZMAX) & (ny > NY))
rep = []
for k in pick:
    s = sk & (cp == k)
    d = (s[fa] != s[fb]); x = np.where(s[fa[d]], fb[d], fa[d])
    lab = np.bincount(L[x], EL[d], 8); lab[v8.SKIN] = 0
    new = int(np.argmax(lab)); L[s] = new
    rep.append({"area_mm2": round(float(area[k]), 2), "z": round(float(zc[k]), 1), "ny": round(float(ny[k]), 2), "to": v8.NAMES[new]})
    print(rep[-1])
z["l"] = L.astype(z["l"].dtype)
np.savez(sys.argv[2], **z)
json.dump(rep, open(H / f"work/x1_{Path(sys.argv[2]).stem}.json", "w"), indent=1)
