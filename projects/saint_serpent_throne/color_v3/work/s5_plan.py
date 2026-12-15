"""s5: head + pause plan per printed plate at the print tilt (scripts/pause_plan.py: slot_ranges, band_counts,
assign_heads_min_pauses, count_stops; 4 heads, margin 0.3 mm, min gap 1.0 mm). Tilt about X: -45 (face up) and 0.
usage: s5_plan.py [prefix=clean]"""
import sys, json
import numpy as np
sys.path[:0] = ["../../../../scripts"]
import pause_plan as pp, pal
pre = sys.argv[1] if len(sys.argv) > 1 else "clean"
def load(p):
    try: z = np.load(f"{pre}_{p}.npz")
    except FileNotFoundError: z = np.load(f"lab_{p}.npz")
    return z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int)
rep = {}
plates = {"saint": ["saint"], "serpent_plate": ["serpent", "pot"], "ONE_saint+serpent+pot": ["saint", "serpent", "pot"]}
for plate, parts in plates.items():
    for deg in (-45.0, 0.0):
        Vs, Fs, Ss = [], [], []; off = 0
        for p in parts:
            V, F, S = load(p)
            if plate.startswith("ONE"):              # glue faces are inside the one piece: not printed
                cp = np.load(f"{pre}_{p}.npz")["cap"].astype(bool); F = F[~cp]; S = S[~cp]
            if not plate.startswith("ONE"): V = pp.tilt(V, deg)   # each object stands on the plate on its own
            Vs.append(V); Fs.append(F + off); Ss.append(S); off += len(V)
        if plate.startswith("ONE"):                  # v3 option: saint + serpent glued as one assembly, tilted together
            V0 = pp.tilt(np.vstack(Vs), deg); Vs = [V0]
        if True:
            pass
        V = np.vstack(Vs); F = np.vstack(Fs); S = np.concatenate(Ss)
        ranges, lo, hi = pp.slot_ranges(V, F, S)
        slots, present = pp.band_counts(lo, hi, S, 0.2, 0.3, float(V[:, 2].max()))
        nmax = int(present.sum(1).max()); over = np.flatnonzero(present.sum(1) > 4)
        plan = pp.assign_heads_min_pauses(ranges, 4, 0.3, 1.0)
        r = {"z_max": round(float(V[:, 2].max()), 2), "ranges": {pal.NAMES[k]: {"z": v["z"], "core_z": v["core_z"], "area_mm2": v["area_mm2"], "gaps": v["gaps"][:6]} for k, v in ranges.items()},
             "max_colours_at_one_height": nmax}
        if len(over):
            r["over_4_heights_mm"] = [round(float(over.min() * 0.2), 1), round(float(over.max() * 0.2), 1)]
            r["over_4_colours"] = [[pal.NAMES[slots[j]] for j in np.flatnonzero(present[i])] for i in over[:: max(1, len(over) // 4)]]
        if plan is None:
            r["plan"] = None
        else:
            n, stops = pp.count_stops(plan)
            r["heads"] = [[(round(a, 2), round(b, 2), pal.NAMES[k]) for a, b, k in segs] for segs in plan]
            r["swaps"] = pp.count_pauses(plan); r["stops"] = n
            r["stop_windows_mm"] = [(round(a, 2), round(b, 2)) for a, b, _ in stops]
        rep[f"{plate}@{int(deg)}"] = r
        print(plate, deg, json.dumps({k: r[k] for k in r if k != "ranges"}), flush=True)
json.dump(rep, open("s5_plan.json", "w"), indent=1)
