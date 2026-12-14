"""v8 READY glue fix: where one part's surface sits inside the other (Tripo fused his fingers / hand into her sleeve
and shoulder; not on the glue caps), move those vertices out onto the other part's surface + GAP, so the printed
parts sit flush on the glue caps.  Only non-cap vertices of IN; topology unchanged.
usage: push_out.py IN.npz OTHER.npz OUT.npz [GAP=0.05]"""
import sys, json
import numpy as np, trimesh
from scipy.spatial import cKDTree
a = dict(np.load(sys.argv[1])); o = np.load(sys.argv[2]); GAP = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
O = trimesh.Trimesh(o["v"], o["f"], process=False)
V = a["v"].astype(float).copy(); F = a["f"].astype(np.int64)
capv = np.zeros(len(V), bool); capv[np.unique(F[a["cap"].astype(bool)])] = True
near = np.where((cKDTree(o["v"]).query(V, distance_upper_bound=2.0)[0] < 2.0) & ~capv)[0]
rep = {"near": int(len(near))}
for it in range(3):
    sd = np.concatenate([trimesh.proximity.signed_distance(O, V[near[i:i + 30000]]) for i in range(0, len(near), 30000)])
    ins = near[sd > -GAP * 0.5]
    rep[f"iter{it}_inside"] = int(len(ins)); rep[f"iter{it}_max"] = round(float(sd.max()), 3)
    if len(ins) == 0: break
    cp, d, tri = trimesh.proximity.closest_point(O, V[ins])
    n = O.face_normals[tri]
    V[ins] = cp + n * GAP
n0 = np.cross(a["v"][F[:, 1]] - a["v"][F[:, 0]], a["v"][F[:, 2]] - a["v"][F[:, 0]])
n1 = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
rep["flipped_faces"] = int(((n0 * n1).sum(1) < 0).sum())
rep["moved_verts"] = int((np.linalg.norm(V - a["v"], axis=1) > 1e-9).sum())
rep["max_move_mm"] = round(float(np.linalg.norm(V - a["v"], axis=1).max()), 3)
a["v"] = V; np.savez(sys.argv[3], **a); print(json.dumps(rep))
