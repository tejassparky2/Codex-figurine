"""Pause plan for bride + groom TOGETHER on one plate, from the colour npz (true labels: white separate from gold).
usage: couple_one_plate_npz.py [SRC=color_r6/out] [tilt...]"""
import sys; sys.path.insert(0, "scripts")
import numpy as np, pause_plan as pp
J = "projects/couple_gown_sherwani/"
src = J + (sys.argv[1] if len(sys.argv) > 1 else "color_r6/out")
tilts = [float(t) for t in sys.argv[2:]] or [-45.0, 0.0]
names = {0: "skin", 1: "black", 2: "white", 3: "gold", 4: "purple"}
for deg in tilts:
    Vs, Fs, Ls, off = [], [], [], 0
    for p in ("bride", "groom"):
        z = np.load(f"{src}/{p}.npz"); V = pp.tilt(np.asarray(z["v"], float), deg)
        Vs.append(V); Fs.append(z["f"].astype(np.int64) + off); Ls.append(z["l"].astype(np.int64) + 1); off += len(V)
        for k in np.unique(z["l"]):
            zz = V[z["f"][z["l"] == k]][:, :, 2]
            print(f"  {p:5s} {names[int(k)]:6s} z {zz.min():6.2f} - {zz.max():6.2f}")
    V, F, S = np.vstack(Vs), np.vstack(Fs), np.concatenate(Ls)
    rng, lo, hi = pp.slot_ranges(V, F, S)
    print(f"== together, tilt {deg}")
    for k, r in rng.items():
        print(f"  {names[k-1]:6s} z {r['z']} gaps {r['gaps'][:5]}")
    plan = pp.assign_heads_min_pauses(rng, 4, 0.3)
    if plan is None:
        print("  NO 4-head plan"); continue
    n, stops = pp.count_stops(plan)
    print(f"  swaps {pp.count_pauses(plan)}, STOPS {n}")
    for h, segs in enumerate(plan):
        print(f"   head {h+1}: " + " -> ".join(f"{names[k-1]} {a:.1f}-{b:.1f}" for a, b, k in segs))
    for s in stops:
        print(f"   stop window {s[0]:.2f}-{s[1]:.2f}")
