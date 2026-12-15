"""r7: are the hip coil loops on the saint joined and thick?  Loop = saint coil-black faces at z 44-68.  Per loop face:
wall thickness = inward ray (-normal) to the next surface of the saint (trimesh on a crop round the loops);
joint = the loop's black region borders non-black saint surface (where the loop meets the robe/arm) - its length in mm."""
import sys, json
import numpy as np, trimesh
sys.path[:0] = ["../../../../scripts"]; import meshops, pal
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; cap = z["cap"].astype(bool)
c = V[F].mean(1); nrm, ar = meshops.face_normals_areas(V, F)
loop = (L == pal.BLACK) & ~cap & (c[:, 2] > 44) & (c[:, 2] < 68)
rep = {}
for side, m in (("left", loop & (c[:, 0] < -10)), ("right", loop & (c[:, 0] > 30)), ("strip", loop & (c[:, 0] > 10) & (c[:, 0] <= 30))):
    if not m.any(): continue
    lo, hi = c[m].min(0) - 8, c[m].max(0) + 8
    crop = np.all((c > lo) & (c < hi), 1)
    tm = trimesh.Trimesh(V, F[crop], process=False)
    idx = np.flatnonzero(m); rng = np.random.default_rng(0); idx = rng.choice(idx, min(1500, len(idx)), replace=False)
    o = c[idx] - nrm[idx] * 0.01; d = -nrm[idx]
    loc, ri, _ = tm.ray.intersects_location(o, d, multiple_hits=False)
    th = np.full(len(idx), np.inf); th[ri] = np.linalg.norm(loc - o[ri], axis=1)
    rep[side] = {"area_mm2": round(float(ar[m].sum()), 1), "thickness_p5_p50": [round(float(np.percentile(th[np.isfinite(th)], q)), 2) for q in (5, 50)] if np.isfinite(th).any() else None,
                 "share_under_1mm": round(float((th < 1.0).mean()), 3), "share_under_1.2mm": round(float((th < 1.2).mean()), 3), "area_under_1.2mm_mm2": round(float(ar[m].sum() * (th < 1.2).mean()), 1), "p1": round(float(np.percentile(th[np.isfinite(th)], 1)), 2) if np.isfinite(th).any() else None, "thin_where": np.round(c[idx[th < 1.2]], 1)[:: max(1, int((th < 1.2).sum() // 6))].tolist()[:6], "bbox": [np.round(c[m].min(0), 1).tolist(), np.round(c[m].max(0), 1).tolist()]}
print(json.dumps(rep)); json.dump(rep, open(sys.argv[2] if len(sys.argv) > 2 else "r7_loops_strength.json", "w"), indent=1)
