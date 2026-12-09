"""seated_sweatshirt_mala color_r1: shared job data.
Working frame = intake frame (print frame: Z up, front -Y, mm) after s0_clean: speck dropped, Bambu level-0
simplify (PROVEN P3), base plane-cut flat, z shifted to 0 and scaled back to 130.00 mm:  p_work = (p_intake - [0,0,Z0]) * S
(Z0, S in work/s0.json).  Labels (JOB.yaml palette order): 0 skin 1 black 2 white 3 red."""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
JOBD = H.parent
ROOT = H.parents[2]
W = H / "work"
for p in (ROOT, ROOT / "scripts", H, H / "tools"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
SKIN, BLACK, WHITE, RED = range(4)
NAMES = ["skin", "black", "white", "red"]
SLICER_HEX = ["#B79A77", "#0E0E10", "#F1ECE1", "#BB1E10"]          # BRIEF palette (Matte Beige, Black, Pure White, Red)
PREVIEW_HEX = ["#C1A084", "#141416", "#F1ECE1", "#BB1E10"]          # as printed (memory previews-in-slicer-colours)


def s0():
    return json.load(open(W / "s0.json"))


def to_work(p):
    d = s0()
    p = np.asarray(p, float).copy()
    p[..., 2] -= d["z0"]
    return p * d["scale"]


def head():
    """Head frame from intake/measure.json moved into the working frame (directions unchanged: uniform scale)."""
    h = json.load(open(JOBD / "intake/measure.json"))["heads"]["person1"]
    out = {k: np.array(h[k], float) for k in ("right", "up", "normal")}
    out["origin"] = to_work(h["origin"])
    sc = s0()["scale"]
    for e in ("eye_l", "eye_r"):
        out[e] = {k: (to_work(v) if k in ("iris", "inner", "outer") else v) for k, v in h[e].items()}
    out["mouth"] = {k: (to_work(v) if k in ("left", "right") else v) for k, v in h["mouth"].items()}
    out["interocular_mm"] = h["interocular_mm"] * sc
    out["yaw"] = float(np.degrees(np.arctan2(-out["normal"][0], -out["normal"][1])))
    return out


def load(name):
    z = np.load(W / name)
    return {k: z[k] for k in z.files}


def areas(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
