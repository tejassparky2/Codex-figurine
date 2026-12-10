"""Which colour merges make a 4-head plan possible? Prints per-variant stops (or NO PLAN) and the colours present per 5 mm band."""
import sys, json, numpy as np
sys.path.insert(0, "../../../scripts"); import pause_plan as PP
z = np.load("strong_a1.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L0 = z["l"].astype(int).copy()
G = json.load(open("staff_geo.json")); m = np.array(G["m"]); d = np.array(G["d"])
c = V[F].mean(1); w = c - m; t = w @ d; r = np.linalg.norm(w - np.outer(t, d), axis=1)
staff = (r < 7) | ((t > 50) & (r < 20))
L0[(L0 == 5) & ~staff & (c[:, 2] > 75) & (c[:, 2] < 100) & (c[:, 1] < -5)] = 1
L0[(L0 == 5) & ~staff] = 3   # gems -> gold
N = ["skin", "black", "white", "gold", "silver", "red"]
blk = (L0 == 1) & (c[:, 2] < 75)
print("black (non-eye) z range", np.percentile(c[blk, 2], [0.1, 50, 99.9]).round(1))
def run(name, S, keep=None):
    for deg in (-45.0, 0.0):
        sel = np.ones(len(F), bool) if keep is None else keep
        Vt = PP.tilt(V, deg)
        rng, lo, hi = PP.slot_ranges(Vt, F[sel], S[sel])
        rng = {k: dict(q, z=q['core_z'], gaps=[g for g in q['gaps'] if g[0] >= q['core_z'][0] and g[1] <= q['core_z'][1]]) for k, q in rng.items()}
        plan = PP.assign_heads_min_pauses(rng, 4, 0.3)
        if plan is None:
            # where do >4 colours overlap?
            zs = np.arange(min(q['z'][0] for q in rng.values()), max(q['z'][1] for q in rng.values()), 0.5)
            cnt = [sum(1 for q in rng.values() if q['z'][0] - .3 <= zz <= q['z'][1] + .3 and not any(g[0] < zz < g[1] for g in q['gaps'])) for zz in zs]
            bad = zs[np.array(cnt) > 4]
            print(f"{name} @ {deg:+.0f}: NO PLAN, >4 colours over {len(bad)*0.5:.1f} mm (z {bad.min():.1f}-{bad.max():.1f}), max {max(cnt)}")
        else:
            n, stops = PP.count_stops(plan)
            print(f"{name} @ {deg:+.0f}: STOPS {n}  " + " | ".join(f"h{h+1}: " + "->".join(f"{N[s[2]]}" for s in segs) for h, segs in enumerate(plan)))
import os
if os.environ.get("ONLYNEW"): run = run
S = L0.copy(); run("as designed", S)
S = L0.copy(); S[S == 4] = 2; run("hair silver->white", S)
S = L0.copy(); S[(L0 == 1) & (c[:, 2] > 40) & (c[:, 2] < 75)] = 3; run("belt black->gold", S)
S = L0.copy(); S[S == 4] = 2; S[(L0 == 1) & (c[:, 2] > 40) & (c[:, 2] < 75)] = 2; run("hair->white + belt->white", S)
S = L0.copy(); S[S == 4] = 2; S[(L0 == 1) & (c[:, 2] > 40) & (c[:, 2] < 75)] = 3; run("hair->white + belt->gold", S)
S = L0.copy(); S[S == 3] = 2; run("gold->white (no trim)", S)
S = L0.copy(); S[S == 3] = 2; S[S == 4] = 2; run("gold->white + hair->white", S)
S = L0.copy(); S[staff & (L0 == 3)] = 5; run("staff all red", S)
S = L0.copy(); S[staff & (L0 == 3)] = 5; S[S == 4] = 2; run("staff all red + hair->white", S)
S = L0.copy(); run("figure only (staff separate)", S, keep=~staff)
S = L0.copy(); S[S == 4] = 2; run("figure only + hair->white", S, keep=~staff)
print("--- staff rod gold, red only on orb/ribbon (t>38) ---")
for tcut in (38, 45):
    S = L0.copy(); S[staff & (L0 == 5) & (t < tcut)] = 3; S[S == 4] = 2; run(f"hair->white + rod gold (red t>{tcut})", S)
    S = L0.copy(); S[staff & (L0 == 5) & (t < tcut)] = 3; run(f"hair silver + rod gold (red t>{tcut})", S)
S = L0.copy(); S[staff & (L0 == 5)] = 3; S[S == 4] = 2; run("hair->white + staff all gold (orb gold)", S)
