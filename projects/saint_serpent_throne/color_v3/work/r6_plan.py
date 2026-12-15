"""r6: head + pause plan per printed plate (scripts/pause_plan.py, 4 heads, margin 0.3, min gap 1.0) at tilt -45 and 0.
usage: r6_plan.py OUT.json plate=part.npz+part.npz ...   (each part stands on the plate on its own; cap faces print)"""
import sys, json
import numpy as np
sys.path[:0] = ["../../../../scripts"]
import pause_plan as pp, pal
out = sys.argv[1]; rep = {}
for spec in sys.argv[2:]:
    plate, files = spec.split("="); files = files.split("+")
    for deg in (-45.0, 0.0):
        Vs, Fs, Ss = [], [], []; off = 0
        for p in files:
            z = np.load(p); V = pp.tilt(z["v"].astype(float), deg); V[:, 2] -= V[:, 2].min()
            Vs.append(V); Fs.append(z["f"].astype(np.int64) + off); Ss.append(z["l"].astype(int)); off += len(V)
        V = np.vstack(Vs); F = np.vstack(Fs); S = np.concatenate(Ss)
        ranges, lo, hi = pp.slot_ranges(V, F, S)
        slots, present = pp.band_counts(lo, hi, S, 0.2, 0.3, float(V[:, 2].max()))
        plan = pp.assign_heads_min_pauses(ranges, 4, 0.3, 1.0)
        r = {"colours": [pal.NAMES[k] for k in ranges], "max_colours_at_one_height": int(present.sum(1).max()),
             "area_mm2": {pal.NAMES[k]: v["area_mm2"] for k, v in ranges.items()}}
        if plan is None: r["stops"] = None
        else:
            n, stops = pp.count_stops(plan); r["stops"] = n
            r["stop_windows_mm"] = [(round(a, 2), round(b, 2)) for a, b, _ in stops]
            r["heads"] = [[(round(a, 2), round(b, 2), pal.NAMES[k]) for a, b, k in segs] for segs in plan]
        rep[f"{plate}@{int(deg)}"] = r
        print(plate, int(deg), r["colours"], "max", r["max_colours_at_one_height"], "stops", r["stops"], r.get("stop_windows_mm"), flush=True)
json.dump(rep, open(out, "w"), indent=1)
