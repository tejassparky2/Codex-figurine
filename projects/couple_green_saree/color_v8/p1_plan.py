"""color_v8 P1: pause plan per person on a coloured npz (every designed feature is already in the labels: eye whites,
irises, bindi, nath gold, ...).  Owner option A (2026-12-08): groom turn -75 tilt -45, bride turn -30 tilt -25.
Turn = p @ Rz (tilt_project.py --turn convention, as color_r1/run_tail.sh), tilt = pause_plan.tilt (about X).
Planner = pause_plan.assign_heads_min_pauses (4 heads, margin 0.3, min_gap 1.0) + count_stops; plus a turn x tilt scan.
usage: p1_plan.py in.npz [out.json] [--scan]"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8
import pause_plan as pp

z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
per = z["person"].astype(int)
OUT = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else str(H / "work/plan.json")
OPT = {"groom": (0, -75.0, -45.0), "bride": (1, -30.0, -25.0)}


def plan(Vp, Fp, Lp, turn, tlt):
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    Vt = pp.tilt(Vp @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]), tlt)
    rng, _, _ = pp.slot_ranges(Vt, Fp, Lp)
    p = pp.assign_heads_min_pauses(rng, 4, 0.3, 1.0)
    if p is None:
        return None, None, rng
    n, stops = pp.count_stops(p)
    return p, (n, stops), rng


res = {}
for who, (pid, turn, tlt) in OPT.items():
    m = per == pid
    Fp = F[m]; used = np.unique(Fp); rm = -np.ones(len(V), np.int64); rm[used] = np.arange(len(used))
    Vp = V[used]; Fp = rm[Fp]; Lp = L[m]
    p, st, rng = plan(Vp, Fp, Lp, turn, tlt)
    r = {"turn": turn, "tilt": tlt, "colours": {v8.NAMES[k]: rng[k]["z"] for k in rng}}
    if p is None:
        r["plan"] = None; print(f"{who} option A (turn {turn}, tilt {tlt}): NO 4-head plan")
    else:
        n, stops = st
        heads = [[(round(a, 2), round(b, 2), v8.NAMES[k]) for a, b, k in segs] for segs in p]
        r.update({"stops": n, "stop_windows": [(round(a, 2), round(b, 2)) for a, b, _ in stops], "heads": heads})
        print(f"{who} option A (turn {turn}, tilt {tlt}): {n} stops, windows {r['stop_windows']}")
        for i, h in enumerate(heads):
            print(f"   head {i + 1}: " + " -> ".join(f"{nm} {a:.1f}-{b:.1f}" for a, b, nm in h))
    if "--scan" in sys.argv:
        best = []
        for t in range(-90, 91, 15):
            for tl in (0, -15, -25, -30, -45):
                _, st2, _ = plan(Vp, Fp, Lp, t, tl)
                if st2 is not None:
                    best.append((st2[0], t, tl))
        best.sort(); r["scan_best"] = best[:8]
        print(f"   scan best (stops, turn, tilt): {best[:8]}")
    res[who] = r
json.dump(res, open(OUT, "w"), indent=1)
