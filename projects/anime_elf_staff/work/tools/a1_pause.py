"""A1 pause plan on strong_a1.npz with rough texture classes (0 skin 1 black 2 white 3 gold 4 silver 5 red).
Irises (red class in the head, brown in the texture) -> black (RULES 4.9). Variants: -45 / 0 deg; red gems -> gold."""
import sys, json, numpy as np
sys.path.insert(0, "../../../scripts"); import pause_plan as PP
from scipy import ndimage
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(int).copy()
G = json.load(open("staff_geo.json")); m = np.array(G["m"]); d = np.array(G["d"])
c = V[F].mean(1); w = c - m; t = w @ d; r = np.linalg.norm(w - np.outer(t, d), axis=1)
staff = (r < 7) | ((t > 50) & (r < 20))
L[(L == 5) & ~staff & (c[:, 2] > 75) & (c[:, 2] < 100) & (c[:, 1] < -5)] = 1        # irises -> black
NAMES = ["skin", "black", "white", "gold", "silver", "red"]
res = {}
for label, gems_to_gold in (("as designed", False), ("red gems -> gold", True)):
    S = L.copy()
    if gems_to_gold: S[(S == 5) & ~staff] = 3
    for deg in (-45.0, 0.0):
        Vt = PP.tilt(V, deg)
        rng, lo, hi = PP.slot_ranges(Vt, F, S)
        # rough texture labels carry specks at every height (A2 cleans them): plan on the 99.8 % core of each colour
        rng = {k: dict(q, z=q['core_z'], gaps=[g for g in q['gaps'] if g[0] >= q['core_z'][0] and g[1] <= q['core_z'][1]]) for k, q in rng.items()}
        plan = PP.assign_heads_min_pauses(rng, 4, 0.3)
        key = f"{label} @ {deg:+.0f}"
        if plan is None: print(key, "NO PLAN"); res[key] = None; continue
        n, stops = PP.count_stops(plan)
        print(f"== {key}: swaps {PP.count_pauses(plan)}, STOPS {n}")
        for k, q in sorted(rng.items()): print(f"   {NAMES[k]:<6} z {q['z'][0]:6.2f}-{q['z'][1]:6.2f} core {q['core_z'][0]:6.2f}-{q['core_z'][1]:6.2f} area {q['area_mm2']:8.1f}")
        for h, segs in enumerate(plan): print(f"   head {h+1}: " + " -> ".join(f"{NAMES[s[2]]} {s[0]:.1f}-{s[1]:.1f}" for s in segs))
        for s in stops: print(f"   stop window {s[0]:.2f}-{s[1]:.2f} mm")
        res[key] = {"stops": n, "plan": [[(round(a, 2), round(b, 2), NAMES[k]) for a, b, k in segs] for segs in plan], "windows": [s[:2] for s in stops]}
json.dump(res, open("pause_a1.json", "w"), indent=1)
