"""Pause plan per part after the split (owner OK 2026-12-15).  Bride: gold prints PURPLE (brushed by hand after).
Scan turn -90..90 step 15 x tilt 0/-25/-45 with the minimising planner; prints every cell and the best plan.
usage: s3_plan.py WHOLE.npz (with person) | PARTS/groom.npz | PARTS/bride.npz"""
import sys; sys.path.insert(0, "scripts")
import numpy as np, pause_plan as pp
N = ["skin", "black", "white", "brown", "purple", "orange", "gold", "red"]
z = np.load(sys.argv[1]); F = z["f"].astype(np.int64); V0 = np.asarray(z["v"], float); L = z["l"].astype(np.int64).copy()
P = z["person"] if "person" in z.files else np.full(len(F), {"groom": 0, "bride": 1}.get(sys.argv[1].replace("\\", "/").split("/")[-1][:-4], 0))
L[L == 6] = 4   # gold -> purple (brushed)
for who, m in (("groom", P == 0), ("bride", P == 1)):
    if not m.any(): continue
    Fm = F[m]; Lm = L[m] + 1; best = None
    print(who, "colours", [N[i] for i in sorted(set((Lm - 1).tolist()))])
    for yaw in range(-90, 91, 15):
        cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); Vy = V0 @ np.array([[cy, sy, 0], [-sy, cy, 0], [0, 0, 1]])
        row = []
        for tilt in (0, -25, -45):
            V = pp.tilt(Vy, tilt) if tilt else Vy; r, _, _ = pp.slot_ranges(V, Fm, Lm)
            pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
            n, st = (None, None) if pl is None else pp.count_stops(pl)
            row.append(f"{tilt}:{'-' if n is None else n}")
            key = (n if n is not None else 99, 0 if tilt == -45 else (1 if tilt == 0 else 2))
            if n is not None and (best is None or key < best[0]): best = (key, yaw, tilt, pl, st)
        print(f"  {who} turn {yaw:4d}: " + "  ".join(row), flush=True)
    if best: print(who, "BEST stops", best[0][0], "turn", best[1], "tilt", best[2], "\n   plan", best[3], "\n   stops", best[4], flush=True)
