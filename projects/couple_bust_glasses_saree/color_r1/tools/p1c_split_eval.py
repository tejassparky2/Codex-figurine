"""OPTION EVAL ONLY (no split is made): if the owner allowed groom | bride as two parts, how many stops would each
need?  Rough person mask: groom = brown + skin/black/white of his head (x < 3, z > 75); bride = the rest.
usage: p1c_split_eval.py IN.npz"""
import sys; sys.path.insert(0, "scripts")
import numpy as np, pause_plan as pp
z = np.load(sys.argv[1]); F = z["f"].astype(np.int64); V0 = np.asarray(z["v"], float); L = z["l"].astype(np.int64).copy()
c = V0[F].mean(1); near = np.linalg.norm(c - np.array([16.0, -25.0, 95.5]), axis=1); L[near < near.min() + 0.6] = 7
import os
for a_, b_ in [m.split(">") for m in os.environ.get("MERGE", "").split(",") if m]: L[L == int(a_)] = int(b_)
g = (L == 3) | ((c[:, 0] < 3) & (c[:, 2] > 75) & np.isin(L, [0, 1, 2]))
for who, m in (("groom", g), ("bride", ~g)):
    Fm = F[m]; Lm = L[m] + 1
    print(who, "colours", sorted(set((Lm - 1).tolist())))
    best = None
    for yaw in range(-90, 91, 30):
        cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        Vy = V0 @ np.array([[cy, sy, 0], [-sy, cy, 0], [0, 0, 1]])
        row = []
        for tilt in (0, -25, -45):
            V = pp.tilt(Vy, tilt) if tilt else Vy; r, _, _ = pp.slot_ranges(V, Fm, Lm)
            pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
            n = None if pl is None else pp.count_stops(pl)[0]; row.append(f"{tilt}:{'-' if n is None else n}")
            if n is not None and (best is None or n < best[0]): best = (n, yaw, tilt)
        print(f"  {who} turn {yaw:4d}: " + "  ".join(row), flush=True)
    print(who, "best", best)
