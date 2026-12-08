"""Compare the fast-chain npz with the approved r1b npz: faces, geometry, labels (area-weighted, nearest face centroid).
usage: fast_compare.py approved.npz fast.npz"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
NM = ["skin", "black", "white", "blue", "orange"]
def ld(p):
    z = np.load(p); V = z["v"].astype(float); F = z["f"].astype(np.int64)
    A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    return V, F, z["l"].astype(int), V[F].mean(1), A
Va, Fa, La, Ca, Aa = ld(sys.argv[1]); Vb, Fb, Lb, Cb, Ab = ld(sys.argv[2])
out = {"faces": [len(Fa), len(Fb)], "area_mm2": [round(Aa.sum(), 1), round(Ab.sum(), 1)]}
if len(Fa) == len(Fb) and np.array_equal(Fa, Fb):
    out["identical_triangles"] = True; out["max_vertex_move_mm"] = float(np.abs(Va - Vb).max()); lb = Lb
else:
    out["identical_triangles"] = False
    d, i = cKDTree(Cb).query(Ca); lb = Lb[i]; out["centroid_dist_p99_mm"] = round(float(np.percentile(d, 99)), 4)
diff = La != lb
out["label_diff_mm2"] = round(float(Aa[diff].sum()), 2); out["label_diff_pct"] = round(100 * Aa[diff].sum() / Aa.sum(), 4)
out["per_colour_mm2_approved_vs_fast"] = {NM[k]: [round(float(Aa[La == k].sum()), 1), round(float(Ab[Lb == k].sum()), 1)] for k in range(5)}
if diff.any():
    c = Ca[diff]; out["diff_bbox"] = [c.min(0).round(1).tolist(), c.max(0).round(1).tolist()]
    from collections import Counter
    out["top_moves"] = {f"{NM[a]}->{NM[b]}": round(float(Aa[diff & (La == a) & (lb == b)].sum()), 2)
                        for a, b in Counter(zip(La[diff], lb[diff])).most_common(6)}
print(json.dumps(out, indent=1))
