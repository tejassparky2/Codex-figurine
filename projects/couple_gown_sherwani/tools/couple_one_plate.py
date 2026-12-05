import sys; sys.path.insert(0, "scripts")
from pathlib import Path
import numpy as np, pause_plan as pp
P = Path("projects/couple_gown_sherwani/models/parts_r6")
parts = [P / "couple_gown_sherwani-bride-U1.3mf", P / "couple_gown_sherwani-groom-U1.3mf"]
names = {"#FFCC33": "gold", "#0E0E10": "black", "#E6BAA8": "skin", "#FFFFFF": "white", "#854C83": "purple"}
for deg in (-45, 0):
    Vs, Fs, Ss, off, hexall = [], [], [], 0, []
    for p in parts:
        V, F, S, hexes = pp.load_painted(p)
        V = pp.tilt(V, deg)
        hx = [h.upper()[:7] for h in hexes]
        for h in hx:
            if h not in hexall: hexall.append(h)
        Ss.append(np.array([hexall.index(hx[s - 1]) + 1 for s in range(1, len(hx) + 1)])[S - 1])
        Vs.append(V); Fs.append(F + off); off += len(V)
    V, F, S = np.vstack(Vs), np.vstack(Fs), np.concatenate(Ss)
    rng, lo, hi = pp.slot_ranges(V, F, S)
    print(f"\n== both on one plate, tilt {deg}")
    for k, r in rng.items():
        print(f"  {names.get(hexall[k-1], hexall[k-1]):6s} z {r['z']} core {r['core_z']} gaps {r['gaps'][:4]}")
    for heads in (4,):
        plan = pp.assign_heads_min_pauses(rng, heads, 0.3)
        if plan is None:
            print("  NO PLAN with 4 heads"); continue
        n, stops = pp.count_stops(plan)
        print(f"  swaps {pp.count_pauses(plan)}, STOPS {n}")
        for h, segs in enumerate(plan):
            print(f"   head {h+1}: " + " -> ".join(f"{names.get(hexall[k-1])} {a:.1f}-{b:.1f}" for a, b, k in segs))
        for s in stops: print(f"   stop window {s[0]:.2f}-{s[1]:.2f}")
