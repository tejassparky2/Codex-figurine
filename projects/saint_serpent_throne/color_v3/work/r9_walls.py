"""r9: thin walls made by the glue joint, on BOTH parts, in the loop zone (x -50..50, z 42..71).  Same test as
r7_loops_strength.py (inward ray from the outer face, -normal), but every outer face (not a sample, not only black)
and only hits on a glue face count.  usage: r9_walls.py OUT.json NAME:PART.npz ...   [WALL 1.2]"""
import sys, json
import numpy as np, trimesh
sys.path[:0] = ["../../../../scripts"]; import meshops, pal
WALL = 1.2; rep = {}
for a in sys.argv[2:]:
    name, p = a.split(":"); z = np.load(p); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    cap = z["cap"].astype(bool) | (z["newcap"].astype(bool) if "newcap" in z.files else False)
    c = V[F].mean(1); nrm, ar = meshops.face_normals_areas(V, F)
    zone = ~cap & (np.abs(c[:, 0]) <= 50) & (c[:, 2] >= 42) & (c[:, 2] <= 71) & (ar > 1e-9)
    crop = (np.abs(c[:, 0]) <= 56) & (c[:, 2] >= 36) & (c[:, 2] <= 77); cid = np.flatnonzero(crop)
    tm = trimesh.Trimesh(V, F[crop], process=False)
    idx = np.flatnonzero(zone); o = c[idx] - nrm[idx] * 0.01
    loc, ri, ti = tm.ray.intersects_location(o, -nrm[idx], multiple_hits=False)
    th = np.full(len(idx), np.inf); th[ri] = np.linalg.norm(loc - o[ri], axis=1); hc = np.zeros(len(idx), bool); hc[ri] = cap[cid[ti]]
    thin = (th < WALL) & hc; r = {"zone_mm2": round(float(ar[idx].sum()), 1), "thin_mm2": round(float(ar[idx][thin].sum()), 1), "thin_under_0.6_mm2": round(float(ar[idx][thin & (th < 0.6)].sum()), 1)}
    r["thin_by_colour_mm2"] = {pal.NAMES[k]: round(float(ar[idx][thin & (L[idx] == k)].sum()), 1) for k in np.unique(L[idx][thin])}
    for side, m in (("left", c[idx, 0] < -10), ("strip", (c[idx, 0] > 10) & (c[idx, 0] <= 30)), ("right", c[idx, 0] > 30), ("middle", np.abs(c[idx, 0]) <= 10)):
        r[side + "_thin_mm2"] = round(float(ar[idx][thin & m].sum()), 1)
    np.save(f"r9_thin_{name}.npy", idx[thin]); rep[name] = r; print(name, json.dumps(r), flush=True)
json.dump(rep, open(sys.argv[1], "w"), indent=1)
