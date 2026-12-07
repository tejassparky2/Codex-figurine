"""couple_green_saree color_r1: shared job data.  Working frame = scan_r1/rough.npz (GLB face order, vertices centred on
their mean in x/y, z from 0, mm at 200 mm).  intake/measure.json is in the bbox-centred frame: point = intake + OFF.
Labels (JOB.yaml order): 0 skin 1 black 2 white 3 gold 4 green 5 red."""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
JOBD = H.parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(H))
OFF = np.array([-1.5137825, 3.5984936, 0.0])
SKIN, BLACK, WHITE, GOLD, GREEN, RED = range(6)
NAMES = ["skin", "black", "white", "gold", "green", "red"]
ROUGH2JOB = np.array([2, 4, 3, 5, 0, 1], np.int16)


def base():
    z = np.load(JOBD / "scan_r1/rough.npz")
    return z["v"].astype(np.float64), z["f"].astype(np.int64), ROUGH2JOB[z["l"]]


def heads():
    """Head frames from intake/measure.json moved into the working frame."""
    m = json.load(open(JOBD / "intake/measure.json"))["heads"]
    out = {}
    for nm, h in m.items():
        d = {k: np.array(h[k], float) for k in ("right", "up", "normal")}
        d["origin"] = np.array(h["origin"], float) + OFF
        for e in ("eye_l", "eye_r"):
            if e in h:
                d[e] = {k: (np.array(v, float) + OFF if k in ("iris", "inner", "outer") else v) for k, v in h[e].items()}
        d["yaw"] = float(np.degrees(np.arctan2(-d["normal"][0], -d["normal"][1])))   # rv yaw that looks face-on
        out[nm] = d
    return out


def person():
    return np.load(H / "seg/person.npy")


def tex_rgb():
    """Per-face texture colour (mean of the intake vertex rgb; same face order)."""
    z = np.load(JOBD / "intake/mesh.npz")
    return z["rgb"][z["f"]].astype(np.float32).mean(1)
