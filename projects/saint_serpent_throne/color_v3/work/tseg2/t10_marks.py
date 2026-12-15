"""tseg2: where the sliced supports really touch: mm2 of OUTER (visible) and glue faces within 0.35 mm of a support-interface move, outer split by front (ny<-0.2) / rest; holes: interface moves inside the pin holes.
usage: t10_marks.py PART.npz SLICE_DIR [pins.json]"""
import sys, json, numpy as np
sys.path[:0] = ["scripts"]; import meshops, fragile_gate as fg
from pathlib import Path
from scipy.spatial import cKDTree
z = np.load(sys.argv[1]); v = z["v"].astype(float); f = z["f"].astype(np.int64); n, a = meshops.face_normals_areas(v, f); cap = z["cap"].astype(bool) | z["base"].astype(bool); c = v[f].mean(1)
conv = fg.gcode_to_model(sys.argv[2], v); P = np.vstack([conv(np.c_[np.array(p[1:]), np.full(len(p) - 1, zc)]) for t, zc, p in fg.parse_gcode(Path(sys.argv[2]) / "plate_1.gcode") if t.lower().startswith("support")] or [np.zeros((0, 3))])
d = cKDTree(P).query(c, distance_upper_bound=0.4)[0] < 0.4; fr = n[:, 1] < -0.2; o = ~cap
r = {"support_points": len(P), "glue_mm2": round(float(a[d & cap].sum()), 1), "outer_mm2": round(float(a[d & o].sum()), 1), "outer_front_facing": round(float(a[d & o & fr].sum()), 1), "outer_by_z30": {int(k * 30): round(float(a[d & o & (c[:, 2] // 30 == k)].sum()), 1) for k in range(5)}}
if len(sys.argv) > 3:
    for i, p in enumerate(json.load(open(sys.argv[3]))):
        at, ax = np.array(p["at"]), np.array(p["axis"], float); ax /= np.linalg.norm(ax); q = P - at; t = q @ ax; rad = np.linalg.norm(q - t[:, None] * ax, axis=1); qf = v[f] - at; tf = qf @ ax; rf = np.linalg.norm(qf - tf[..., None] * ax, axis=-1); w = (rf.max(1) < 1.1) & (np.abs(tf).max(1) < 5.2) & (np.abs(tf).max(1) > 0.8)
        if not w.any(): continue
        sg = np.sign(tf[w].mean()); r[f"pin{i}_support_in_hole"] = int(((rad < 0.9) & (t * sg > 0.6) & (t * sg < 5)).sum())      # the part's own side only
print(Path(sys.argv[2]).name, json.dumps(r))
