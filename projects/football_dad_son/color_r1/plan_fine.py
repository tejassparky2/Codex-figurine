"""color_r1: fine turn x tilt scan on work/plan_labels2.npz (all features: teeth white, dad watch black) with an
optional merge; prints each feasible plan with its stop windows (narrowest window first matters for the printer).
usage: plan_fine.py turns(a:b:step) tilts(a:b:step) [watch_blue] -> plan_fine.json"""
import sys, json
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, job
import pause_plan as pp
from plan_detail_fd import detail

z = np.load(job.H / "work/plan_labels2.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
c = V[F].mean(1); x, y, zz = c.T
if len(sys.argv) > 3 and sys.argv[3] == "watch_blue":
    L[(x > -50) & (x < -30) & (zz > 66) & (zz < 90) & (L == job.BLACK)] = job.BLUE
rng = lambda s: np.arange(*[float(t) for t in s.split(":")])
res = []
for tilt in rng(sys.argv[2]):
    row = []
    for turn in rng(sys.argv[1]):
        d = detail(V, F, L, turn, tilt)
        row.append(f"{turn:+.0f}:{'-' if d is None else d['stops']}")
        if d is not None:
            res.append(d)
    print(f"tilt {tilt:+.0f}: " + " ".join(row), flush=True)
res.sort(key=lambda d: (d["stops"], -min([b - a for a, b in d["windows"]] or [99])))
for d in res[:6]:
    print(json.dumps(d))
json.dump(res, open(job.H / "plan_fine.json", "w"), indent=1)
