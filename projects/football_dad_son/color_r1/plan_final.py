"""color_r1: the pause plan on the coloured labels (watch orange, owner option B) at tilt -45, turns -30..0 step 5,
and the chosen turn in detail.  usage: plan_final.py labels.npz out.json [turn]"""
import sys, json
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "scripts")
import numpy as np
from plan_detail_fd import detail
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
res = {"scan": {}}
for t in range(-35, 6, 5):
    d = detail(V, F, L, t, -45.0)
    res["scan"][t] = None if d is None else {"stops": d["stops"], "windows": d["windows"]}
    print(t, res["scan"][t], flush=True)
T = float(sys.argv[3]) if len(sys.argv) > 3 else -15.0
res["plan"] = detail(V, F, L, T, -45.0)
print(json.dumps(res["plan"], indent=1))
json.dump(res, open(sys.argv[2], "w"), indent=1)
