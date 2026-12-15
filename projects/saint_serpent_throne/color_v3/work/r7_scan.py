"""r7: orientation scan (turn about Z every 15 deg x tilt about X) for a 4-head pause plan on ONE printed part
(precedent projects/couple_gown_sherwani/tools/orient_scan.py). Glue faces (cap) are hidden: left out of the plan
(they print in whatever colour is loaded at their height).
usage: r7_scan.py PART.npz OUT.json [tilts=0,-15,-25,-35,-45,-55,15,25] [--hide MASK.npy]"""
import sys, json, time
import numpy as np
sys.path[:0] = ["../../../../scripts"]
import pause_plan as pp, pal
z = np.load(sys.argv[1]); out = sys.argv[2]
tilts = [float(t) for t in (sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else "0,-15,-25,-35,-45,-55,15,25").split(",")]
F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); V0 = np.asarray(z["v"], float)
keep = ~z["cap"].astype(bool)
if "--hide" in sys.argv: keep &= ~np.load(sys.argv[sys.argv.index("--hide") + 1])
F = F[keep]; L = L[keep]
res = []; t0 = time.time()
TURNS = [float(t) for t in sys.argv[sys.argv.index("--turns") + 1].split(",")] if "--turns" in sys.argv else range(0, 360, 15)
for yaw in TURNS:
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    Vy = V0 @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    for tilt in tilts:
        V = pp.tilt(Vy, tilt); V = V - [0, 0, V[:, 2].min()]
        r, lo, hi = pp.slot_ranges(V, F, L)
        slots, present = pp.band_counts(lo, hi, L, 0.2, 0.3, float(V[:, 2].max()))
        cnt = present.sum(1); nmax = int(cnt.max()); over = np.flatnonzero(cnt > 4)
        row = {"turn": yaw, "tilt": tilt, "max_colours": nmax, "over4_mm": round(float(len(over) * 0.2), 1)}
        if nmax <= 4:
            pl = pp.assign_heads_min_pauses(r, 4, 0.3, 1.0, node_cap=50000)
            row["stops"] = None if pl is None else pp.count_stops(pl)[0]
            if pl is not None:
                row["windows"] = [(round(a, 2), round(b, 2)) for a, b, _ in pp.count_stops(pl)[1]]
                row["heads"] = [[(round(a, 2), round(b, 2), pal.NAMES[k]) for a, b, k in segs] for segs in pl]
        else:
            row["stops"] = None
            row["over4_colours"] = sorted({pal.NAMES[slots[j]] for i in over for j in np.flatnonzero(present[i])})
        res.append(row)
    print(yaw, [(r_["tilt"], r_["max_colours"], r_["over4_mm"], r_["stops"]) for r_ in res[-len(tilts):]], f"{time.time()-t0:.0f}s", flush=True)
ok = [r_ for r_ in res if r_["stops"] is not None]
best = sorted(ok, key=lambda r_: (r_["stops"], abs(r_["tilt"] + 45)))[:10] if ok else sorted(res, key=lambda r_: (r_["over4_mm"], r_["max_colours"]))[:10]
json.dump({"part": sys.argv[1], "plans_found": len(ok), "best": best, "all": res}, open(out, "w"), indent=1)
print("plans found", len(ok)); print(json.dumps(best[:10])[:3000])
