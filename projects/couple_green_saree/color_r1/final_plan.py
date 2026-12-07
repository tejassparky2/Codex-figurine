"""color_r1: the pause plan on the FINAL part labels at the owner's orientation (2026-12-08, option A):
groom turn -75 tilt -45, bride turn -30 tilt -25 (turn = about Z before the X tilt, the same convention as
tilt_project.py --turn: p' = p @ Rz @ Rx).  Also scans the neighbouring turns.  usage: final_plan.py parts_dir out.json"""
import sys, json
sys.path.insert(0, "projects/couple_green_saree/color_r1"); sys.path.insert(0, "scripts")
import numpy as np
import pause_plan as pp
from plan_detail import detail

ORIENT = {"groom": (-75.0, -45.0), "bride": (-30.0, -25.0)}
res = {}
for who, (turn, tilt) in ORIENT.items():
    z = np.load(f"{sys.argv[1]}/{who}.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
    P = np.zeros(len(F), int)
    d = detail(V, F, L, P, 0, turn, tilt)
    scan = {}
    for t in range(int(turn) - 30, int(turn) + 31, 15):
        dd = detail(V, F, L, P, 0, t, tilt)
        scan[t] = None if dd is None else dd["stops"]
    res[who] = {"plan": d, "turn_scan_stops": scan}
    print(who, json.dumps(d), "\n  turn scan:", scan, flush=True)
json.dump(res, open(sys.argv[2], "w"), indent=1)
