"""A2 pause plan: figure_a2 (hair silver -> white, irises -> black, sleeve = skin) at -45 and straight; staff 2 colours."""
import sys, json, numpy as np
sys.path.insert(0, "../../../scripts"); import pause_plan as PP
z = np.load("figure_a2.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int).copy()
c = V[F].mean(1); L[(L == 5) & (c[:, 2] > 75) & (c[:, 2] < 100) & (c[:, 1] < -5)] = 1   # irises -> black (RULES 4.9)
L[np.isin(z["kind"], [1, 4, 9])] = 0; L[L == 4] = 2                                                                           # hair silver -> Pure White
NAMES = ["skin", "black", "white", "gold", "silver", "red"]; res = {}
for deg in (-45.0, 0.0):
    rng, lo, hi = PP.slot_ranges(PP.tilt(V, deg), F, L)
    rng = {k: dict(q, z=q['core_z'], gaps=[g for g in q['gaps'] if g[0] >= q['core_z'][0] and g[1] <= q['core_z'][1]]) for k, q in rng.items()}
    plan = PP.assign_heads_min_pauses(rng, 4, 0.3)
    if plan is None: print(deg, "NO PLAN", {NAMES[k]: (round(q['z'][0], 1), round(q['z'][1], 1)) for k, q in rng.items()}); res[deg] = None; continue
    n, stops = PP.count_stops(plan); print(f"figure @ {deg:+.0f}: colours {[NAMES[k] for k in sorted(rng)]}, STOPS {n}")
    for h, segs in enumerate(plan): print(f"   head {h+1}: " + " -> ".join(f"{NAMES[s[2]]} {s[0]:.1f}-{s[1]:.1f}" for s in segs))
    res[deg] = n
json.dump({str(k): v for k, v in res.items()}, open("pause_a2.json", "w"))
s = np.load("staff_print.npz"); print("staff (print pose): colours", sorted(set(NAMES[k] for k in np.unique(s["l"]))), "-> 2 heads, 0 stops")
