"""Turn (about Z) x tilt (about X) scan for a 4-head pause plan on ONE mesh (the whole couple as Tripo made it).
usage: orient_scan.py couple.npz"""
import sys; sys.path.insert(0, "scripts")
import numpy as np, pause_plan as pp
z = np.load(sys.argv[1]); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64) + 1; V0 = np.asarray(z["v"], float)
for yaw in range(-40, 45, 10):
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    Vy = V0 @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    row = []
    for tilt in range(-60, -25, 5):
        V = pp.tilt(Vy, tilt); r, _, _ = pp.slot_ranges(V, F, L)
        pl = pp.assign_heads_min_pauses(r, 4, 0.3, node_cap=20000)
        row.append(f"{tilt}:{'-' if pl is None else pp.count_stops(pl)[0]}")
    print(f"turn {yaw:4d}: " + "  ".join(row), flush=True)
