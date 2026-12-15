"""krishna color_r1g (copy of color_r1d/plan_final_r1d.py, mesh krishna_r1g.npz): re-run the pause plan on the FINAL labels (work/krishna_r1.npz), straight (tilt 0, turn 0), and
-45 for the record; variant A (black feather centre) and B (blue centre on its own slot).  -> work/plan_final.json"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1")
import numpy as np, job
sys.path.insert(0, str(job.ROOT / "pipeline")); sys.path.insert(0, str(job.ROOT / "scripts"))
import pause_plan as pp
z = np.load(job.H.parent / "color_r1g/work/krishna_r1g.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
# feather centre on the r1b mesh: black faces inside the feather eye (r1 s7c rule: centroid within 4 mm of the s2b centre)
import json as _j
fc = np.array(_j.load(open(job.W / "s2b.json"))["feather_centre_xyz"]); _c = V[F].mean(1)
cen = (L == job.BLACK) & (np.linalg.norm(_c - fc, axis=1) < 4.0) & (_c[:, 2] > 106)
names = job.NAMES + ["blue"]; out = {}
for fv in ("A", "B"):
    Lx = L.copy()
    if fv == "B":
        Lx[cen] = 6
    for tilt in (0, -45):
        Vt = pp.tilt(V, tilt); r, _, _ = pp.slot_ranges(Vt, F, Lx)
        pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
        if pl is None:
            out[f"{fv}_tilt{tilt}"] = None; print(fv, tilt, "NO PLAN"); continue
        n, stops = pp.count_stops(pl)
        desc = [[(names[k], round(lo, 2), round(hi, 2)) for lo, hi, k in segs] for segs in pl]
        out[f"{fv}_tilt{tilt}"] = {"stops": n, "windows": [(round(a, 2), round(b, 2)) for a, b, _ in stops], "heads": desc}
        print(fv, tilt, n, [(round(a, 2), round(b, 2)) for a, b, _ in stops], desc)
json.dump(out, open(job.H.parent / "color_r1g/work/plan_final_r1g.json", "w"), indent=1)
