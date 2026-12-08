"""football_dad_son color_r1: shared job data.  Working frame = work/e2e-4.npz (= intake frame: Z up, front -Y, mm at
180 mm, standing on z 0).  Labels (JOB.yaml palette order): 0 skin 1 black 2 white 3 blue 4 orange.
person: 0 dad (person1, kneeling, viewer's left), 1 boy (person2)."""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
JOBD = H.parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(H))
SKIN, BLACK, WHITE, BLUE, ORANGE = range(5)
NAMES = ["skin", "black", "white", "blue", "orange"]
HEX = ["#E6BAA8", "#0E0E10", "#FFFFFF", "#01387B", "#F9A800"]
BASE = H / "work/e2e-4.npz"


def base():
    z = np.load(BASE)
    return z["v"].astype(np.float64), z["f"].astype(np.int64), z["rgb"]


def heads():
    m = json.load(open(JOBD / "intake/measure.json"))["heads"]
    out = {}
    for nm, h in m.items():
        if "origin" not in h:
            continue
        d = {k: np.array(h[k], float) for k in ("origin", "right", "up", "normal")}
        for e in ("eye_l", "eye_r"):
            if e in h and h[e].get("status") == "ok":
                d[e] = {k: (np.array(v, float) if isinstance(v, list) else v) for k, v in h[e].items()}
        d["yaw"] = float(np.degrees(np.arctan2(-d["normal"][0], -d["normal"][1])))
        out[nm] = d
    return out
