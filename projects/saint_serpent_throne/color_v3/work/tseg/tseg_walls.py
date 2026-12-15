"""tseg: thin walls on the WHOLE part (r9_walls.py test on every outer face, not only the loop zone).  Inward ray (-normal)
from each outer face; wall = distance to the next surface.  thin_glue = wall < 1.2 mm and the ray hits a glue face (made by
the split); thin_any = wall < 1.2 mm whatever it hits (also Tripo's own thin robe edges, fingers, hood rims).
Reports by colour and by region (loops x |..| z 42-71, robe/lap z < 42, upper z > 71).  usage: tseg_walls.py OUT.json NAME:PART.npz ..."""
import sys, json
import numpy as np, trimesh
sys.path[:0] = ["..", "../../../../../scripts"]; import meshops, pal
WALL = 1.2; rep = {}
for a in sys.argv[2:]:
    name, p = a.split(":"); z = np.load(p); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    cap = z["cap"].astype(bool) | (z["newcap"].astype(bool) if "newcap" in z.files else False)
    c = V[F].mean(1); nrm, ar = meshops.face_normals_areas(V, F)
    idx = np.flatnonzero(~cap & (ar > 1e-9)); tm = trimesh.Trimesh(V, F, process=False)
    o = c[idx] - nrm[idx] * 0.01
    loc, ri, ti = tm.ray.intersects_location(o, -nrm[idx], multiple_hits=False)
    th = np.full(len(idx), np.inf); th[ri] = np.linalg.norm(loc - o[ri], axis=1); hc = np.zeros(len(idx), bool); hc[ri] = cap[ti]
    tg = (th < WALL) & hc; ta = th < WALL; A = ar[idx]; cz = c[idx, 2]
    r = {"outer_mm2": round(float(A.sum()), 1), "thin_glue_mm2": round(float(A[tg].sum()), 1), "thin_glue_under_0.6_mm2": round(float(A[tg & (th < 0.6)].sum()), 1),
         "thin_any_mm2": round(float(A[ta].sum()), 1),
         "thin_glue_by_colour": {pal.NAMES[k]: round(float(A[tg & (L[idx] == k)].sum()), 1) for k in np.unique(L[idx][tg])},
         "thin_glue_by_zone": {"z<42": round(float(A[tg & (cz < 42)].sum()), 1), "loops z42-71": round(float(A[tg & (cz >= 42) & (cz <= 71)].sum()), 1), "z>71": round(float(A[tg & (cz > 71)].sum()), 1)},
         "thin_glue_where": np.round(c[idx[tg]][:: max(1, int(tg.sum()) // 6)], 1).tolist()[:6]}
    np.save(f"thin_{name}.npy", idx[tg]); rep[name] = r; print(name, json.dumps(r), flush=True)
json.dump(rep, open(sys.argv[1], "w"), indent=1)
