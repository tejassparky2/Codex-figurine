"""edge angle of each part along its visible outline: angle (inside the part) between outer face and glue face at every seam
edge.  usage: wedge.py OUT.json NAME:PART.npz ...   length-weighted: mm of outline under 30 / 45 / 60 deg."""
from jlib import *
import json
rep = {}
for a in sys.argv[2:]:
    nm, p = a.split(":"); z = np.load(p); v = z["v"].astype(float); f = z["f"].astype(np.int64); cap = z["cap"].astype(bool); n = meshops.face_normals_areas(v, f)[0]; c = v[f].mean(1)
    e = np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1); fi = np.tile(np.arange(len(f)), 3); k = e[:, 0] * (len(v) + 1) + e[:, 1]; o = np.argsort(k, kind="stable"); k = k[o]; s = np.flatnonzero(k[1:] == k[:-1]); A, B = fi[o[s]], fi[o[s + 1]]
    m = cap[A] != cap[B]; A, B = A[m], B[m]; E = e[o[s[m]]]; ln = np.linalg.norm(v[E[:, 0]] - v[E[:, 1]], axis=1); mid = v[E].mean(1)
    # smooth both normals over 0.8 mm: area mean of outer / glue faces near the edge point
    ar = meshops.face_areas(v, f); NN = []
    for q in (~cap, cap):
        T = cKDTree(c[q]); nb = T.query(mid, k=40, distance_upper_bound=0.8, workers=-1)[1]; W = np.r_[ar[q], 0][nb]; NN.append((np.r_[n[q], np.zeros((1, 3))][nb] * W[..., None]).sum(1))
    u = [x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9) for x in NN]; ang = 180 - np.degrees(np.arccos(np.clip((u[0] * u[1]).sum(1), -1, 1)))
    cv = ((mid - c[np.where(cap[A], B, A)]) * u[1]).sum(1)      # informative only
    rep[nm] = {"outline_mm": round(float(ln.sum()), 1), "under_30deg_mm": round(float(ln[ang < 30].sum()), 1), "under_45": round(float(ln[ang < 45].sum()), 1), "under_60": round(float(ln[ang < 60].sum()), 1), "median_deg": round(float(np.median(ang)), 0)}
    w = ang < 45; b = np.round(mid[w] / 6).astype(int); ub, inv = np.unique(b, axis=0, return_inverse=True); L_ = np.bincount(inv.ravel(), weights=ln[w]); t = np.argsort(-L_)[:10]
    rep[nm]["worst_6mm_cells [xyz, mm, mean outer normal]"] = [[(ub[i] * 6).tolist(), round(float(L_[i]), 1), np.round(u[0][w][inv.ravel() == i].mean(0), 1).tolist()] for i in t]; print(nm, json.dumps(rep[nm]), flush=True)
json.dump(rep, open(sys.argv[1], "w"), indent=1)
