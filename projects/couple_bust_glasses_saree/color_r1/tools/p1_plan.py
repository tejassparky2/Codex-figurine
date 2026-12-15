"""PAUSE PLAN FIRST (PROVEN P1): turn x tilt scan on the WHOLE piece (one piece as Tripo made it) with every designed
colour present: the body labels + the bindi (red, a 1.2 mm disc at BINDI) + eye whites / teeth already in the labels.
Minimising planner (assign_heads_min_pauses) + count_stops.  usage: p1_plan.py IN.npz [BX BY BZ]"""
import sys, json; sys.path.insert(0, "scripts")
import numpy as np, pause_plan as pp
z = np.load(sys.argv[1]); F = z["f"].astype(np.int64); V0 = np.asarray(z["v"], float); L = z["l"].astype(np.int64).copy()
B = np.array([float(a) for a in sys.argv[2:5]]) if len(sys.argv) > 4 else np.array([16.0, -25.0, 95.5])
c = V0[F].mean(1); near = np.linalg.norm(c - B, axis=1)
if near.min() > 3: print("WARN bindi point is", near.min().round(2), "mm off the surface")
L[near < near.min() + 0.6] = 7          # red
NAMES = ["skin", "black", "white", "brown", "purple", "orange", "gold", "red"]
S = L + 1
res = {}
for yaw in list(range(-90, 91, 15)):
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    Vy = V0 @ np.array([[cy, sy, 0], [-sy, cy, 0], [0, 0, 1]])
    row = []
    for tilt in (0, -15, -25, -35, -45, -55):
        V = pp.tilt(Vy, tilt) if tilt else Vy; r, _, _ = pp.slot_ranges(V, F, S)
        pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
        n = None if pl is None else pp.count_stops(pl)[0]
        res[f"{yaw},{tilt}"] = n; row.append(f"{tilt}:{'-' if n is None else n}")
    print(f"turn {yaw:4d}: " + "  ".join(row), flush=True)
# detail: colours present at each height, upright and -45
for tilt in (0, -45):
    V = pp.tilt(V0, tilt) if tilt else V0; r, _, _ = pp.slot_ranges(V, F, S)
    print(f"tilt {tilt}: colour Z ranges:", {NAMES[k - 1]: (round(a, 1), round(b, 1)) for k, (a, b) in sorted(r.items())} if isinstance(r, dict) else r)
json.dump(res, open(sys.argv[1].replace(".npz", "_plan_scan.json"), "w"), indent=0)
