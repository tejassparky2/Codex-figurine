"""color_r1: finer tilt x turn scan on the coarse designed labels (work/plan_labels_full.npz from plan_check.py):
largest face-up tilt that still gives <= 2 stops, per person.
usage: tilt_scan.py labels.npz out.json [tilts=-40,-35,-25,-20] [people=her]"""
import sys, json
sys.path.insert(0, "scripts")
import numpy as np
import pause_plan as pp

z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int); P = z["p"]
N = ["skin", "black", "white", "gold", "green", "red"]
res = {}
TILTS = [int(t) for t in sys.argv[3].split(",")] if len(sys.argv) > 3 else [-40, -35, -25, -20]
WHO = sys.argv[4].split(",") if len(sys.argv) > 4 else ["her"]
for who, nm in ((1, "her"), (0, "him")):
    if nm not in WHO:
        continue
    m = P == who; Fp, Lp = F[m], L[m]
    rows = {}
    for tilt in TILTS:
        row = {}
        for yaw in range(-90, 91, 15):
            cz, sz = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
            Vt = pp.tilt(V @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]]), tilt)
            r, _, _ = pp.slot_ranges(Vt, Fp, Lp)
            pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
            row[yaw] = None if pl is None else pp.count_stops(pl)[0]
        rows[tilt] = row
        print(f"{nm} tilt {tilt:+d}: " + " ".join(f"{y:+d}:{'-' if s is None else s}" for y, s in row.items()), flush=True)
    res[nm] = rows
json.dump(res, open(sys.argv[2], "w"), indent=1)
