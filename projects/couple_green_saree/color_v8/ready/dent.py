"""Fit part B to a FIXED part A (owner already painted/printing A): wherever A's surface pokes into B (Tripo fused
contacts next to the glue caps), press B's surface in under it (smooth dent, radius R, depth + GAP), repeat until
no A vertex is inside B.  Only B's vertices move; topology unchanged.  usage: dent.py A.npz B.npz OUT.npz"""
import sys, json
import numpy as np, trimesh
from scipy.spatial import cKDTree
A = np.load(sys.argv[1]); b = dict(np.load(sys.argv[2])); GAP, R = 0.06, 0.6
VA = A["v"].astype(float); FA = A["f"].astype(np.int64)
capA = np.zeros(len(VA), bool); capA[np.unique(FA[A["cap"].astype(bool)])] = True
V = b["v"].astype(float).copy(); F = b["f"].astype(np.int64); V0 = V.copy()
capB = np.zeros(len(V), bool); capB[np.unique(F[b["cap"].astype(bool)])] = True
cand = np.where((cKDTree(V).query(VA, distance_upper_bound=2.0)[0] < 2.0) & ~capA)[0]
rep = {"cand": int(len(cand))}
for it in range(12):
    B = trimesh.Trimesh(V, F, process=False)
    sd = trimesh.proximity.signed_distance(B, VA[cand])
    ins = cand[sd > -GAP * 0.5]
    rep[f"it{it}"] = [int(len(ins)), round(float(sd.max()), 3)]
    if len(ins) == 0: break
    cp, _, tri = trimesh.proximity.closest_point(B, VA[ins])
    n = B.face_normals[tri]; depth = np.clip(sd[sd > -GAP * 0.5], 0, None) + GAP
    tree = cKDTree(V); disp = np.zeros_like(V); best = np.zeros(len(V))
    for p, nn, dp in zip(cp, n, depth):
        idx = tree.query_ball_point(p, R)
        if not idx: continue
        idx = np.array(idx); idx = idx[~capB[idx]]
        dist = np.linalg.norm(V[idx] - p, axis=1); w = np.clip(1 - dist / R, 0, 1) ** 0.5
        m = dp * w
        up = m > best[idx]; best[idx[up]] = m[up]; disp[idx[up]] = -nn * m[up, None]
    V = V + disp
n0 = np.cross(V0[F[:, 1]] - V0[F[:, 0]], V0[F[:, 2]] - V0[F[:, 0]]); n1 = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
mv = np.linalg.norm(V - V0, axis=1)
rep.update(moved=int((mv > 1e-9).sum()), max_move=round(float(mv.max()), 3), flipped=int(((n0 * n1).sum(1) < 0).sum()))
b["v"] = V; np.savez(sys.argv[3], **b); print(json.dumps(rep))
