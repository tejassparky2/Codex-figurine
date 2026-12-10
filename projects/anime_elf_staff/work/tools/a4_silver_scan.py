"""Silver hair feasibility with the staff separate (owner 2026-12-10 asks silver hair + brows). Uses a1_merge_scan setup."""
import sys, json, numpy as np
sys.path.insert(0, "../../../scripts"); import pause_plan as PP
z = np.load("strong_a1.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L0 = z["l"].astype(int).copy()
G = json.load(open("staff_geo.json")); m = np.array(G["m"]); d = np.array(G["d"])
c = V[F].mean(1); w = c - m; t = w @ d; r = np.linalg.norm(w - np.outer(t, d), axis=1)
staff = (r < 7) | ((t > 50) & (r < 20)); keep = ~staff
L0[(L0 == 5) & ~staff] = 3
N = ["skin", "black", "white", "gold", "silver", "red"]
belt = (L0 == 1) & (c[:, 2] > 40) & (c[:, 2] < 75)
for nm, msk in (("silver", L0 == 4), ("black", L0 == 1), ("gold", L0 == 3), ("skin", L0 == 0), ("white", L0 == 2), ("belt", belt)):
    print(f"{nm:7s} z {np.percentile(c[msk & keep, 2], [0.5, 99.5]).round(1)}")
def run(name, S):
    for deg in (-45.0, 0.0):
        Vt = PP.tilt(V, deg)
        rng, lo, hi = PP.slot_ranges(Vt, F[keep], S[keep])
        rng = {k: dict(q, z=q['core_z'], gaps=[g for g in q['gaps'] if g[0] >= q['core_z'][0] and g[1] <= q['core_z'][1]]) for k, q in rng.items()}
        plan = PP.assign_heads_min_pauses(rng, 4, 0.3)
        if plan is None:
            zs = np.arange(min(q['z'][0] for q in rng.values()), max(q['z'][1] for q in rng.values()), 0.5)
            cnt = [sum(1 for q in rng.values() if q['z'][0] - .3 <= zz <= q['z'][1] + .3 and not any(g[0] < zz < g[1] for g in q['gaps'])) for zz in zs]
            bad = zs[np.array(cnt) > 4]
            print(f"{name} @ {deg:+.0f}: NO PLAN, >4 over {len(bad)*0.5:.1f} mm (z {bad.min():.1f}-{bad.max():.1f})")
        else:
            n, stops = PP.count_stops(plan)
            print(f"{name} @ {deg:+.0f}: STOPS {n}  " + " | ".join(f"h{h+1}: " + "->".join(f"{N[s[2]]}" for s in segs) for h, segs in enumerate(plan)))
S = L0.copy(); run("silver hair, as designed", S)
S = L0.copy(); S[belt] = 3; run("silver + belt gold", S)
S = L0.copy(); S[belt] = 2; run("silver + belt white", S)
S = L0.copy(); S[belt] = 4; run("silver + belt silver", S)
S = L0.copy(); S[S == 3] = 2; run("silver + gold->white", S)
S = L0.copy(); S[S == 3] = 4; run("silver + gold trims->silver", S)
S = L0.copy(); S[S == 2] = 4; run("silver + coat/white->silver", S)
