"""r9: the r7_loops_strength.py table (saint coil black z 44-68, inward ray, wall < 1.2 mm) on EVERY loop face, split by what the
ray hits: a glue face (made by the joint) or the saint's own outer surface (the sculpt: creases where the coil meets arm/robe),
and by distance from the seam (<= 1 mm = the wedge where the joint meets the surface; > 1 mm = a shelf).
usage: r9_loops_table.py OUT.json TAG:SAINT.npz ..."""
import sys, json
import numpy as np, trimesh
from scipy.spatial import cKDTree
sys.path[:0] = ["../../../../scripts"]; import meshops, pal
rep = {}
for a in sys.argv[2:]:
    tag, p = a.split(":"); z = np.load(p); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; cap = z["cap"].astype(bool) | z["newcap"].astype(bool)
    c = V[F].mean(1); nrm, ar = meshops.face_normals_areas(V, F)
    loop = (L == pal.BLACK) & ~cap & (c[:, 2] > 44) & (c[:, 2] < 68) & (ar > 1e-9)
    crop = (np.abs(c[:, 0]) < 60) & (c[:, 2] > 34) & (c[:, 2] < 78); cid = np.flatnonzero(crop); tm = trimesh.Trimesh(V, F[crop], process=False)
    idx = np.flatnonzero(loop); o = c[idx] - nrm[idx] * 0.01
    loc, ri, ti = tm.ray.intersects_location(o, -nrm[idx], multiple_hits=False)
    th = np.full(len(idx), np.inf); th[ri] = np.linalg.norm(loc - o[ri], axis=1); hc = np.zeros(len(idx), bool); hc[ri] = cap[cid[ti]]
    vc = np.zeros(len(V), bool); vc[F[cap].ravel()] = True; vo = np.zeros(len(V), bool); vo[F[~cap].ravel()] = True
    ds = cKDTree(V[vc & vo]).query(c[idx])[0]; A = ar[idx]; r = {}
    for side, m in (("left", c[idx, 0] < -10), ("strip", (c[idx, 0] > 10) & (c[idx, 0] <= 30)), ("right", c[idx, 0] > 30)):
        t = m & (th < 1.2)
        r[side] = {"area_mm2": round(float(A[m].sum()), 1), "under_1.2_mm2": round(float(A[t].sum()), 1), "share": round(float(A[t].sum() / max(A[m].sum(), 1e-9)), 3),
                   "glue_behind_mm2": round(float(A[t & hc].sum()), 1), "glue_behind_shelf_over_1mm_from_seam_mm2": round(float(A[t & hc & (ds > 1.0)].sum()), 1),
                   "glue_behind_wedge_at_seam_mm2": round(float(A[t & hc & (ds <= 1.0)].sum()), 1), "own_surface_behind_mm2": round(float(A[t & ~hc].sum()), 1),
                   "wall_p5_p50_mm": [round(float(np.percentile(th[m & np.isfinite(th)], q)), 2) for q in (5, 50)]}
    rep[tag] = r; print(tag, json.dumps(r), flush=True)
json.dump(rep, open(sys.argv[1], "w"), indent=1)
