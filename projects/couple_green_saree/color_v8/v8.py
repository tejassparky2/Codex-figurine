"""color_v8 shared job data (new Tripo mesh couple_v8_mv_bec3e380).  Working frame = color_v8/intake (fig.py measure:
bbox-centred x/y, z 0..200 mm, same face order as the GLB).  Labels (JOB.yaml order): 0 skin 1 black 2 white 3 gold
4 green 5 red.  Head frames: work/heads.json (frames_v8.py, MediaPipe on texture renders + ray hits)."""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
JOBD = H.parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(H))
SKIN, BLACK, WHITE, GOLD, GREEN, RED = range(6)
NAMES = ["skin", "black", "white", "gold", "green", "red"]
ROUGH2JOB = np.array([2, 4, 3, 5, 0, 1], np.int16)


def mesh():
    z = np.load(H / "intake/mesh.npz")
    return z["v"].astype(np.float64), z["f"].astype(np.int64)


def base():
    V, F = mesh()
    return V, F, ROUGH2JOB[np.load(H / "scan/rough.npz")["l"]]


def heads():
    return json.load(open(H / "work/heads.json"))


def frame(who):
    h = heads()[who]
    return tuple(np.asarray(h[k], float) for k in ("origin", "right", "up", "normal")) + (float(h["interocular_mm"]),)


def tex_rgb():
    z = np.load(H / "intake/mesh.npz")
    return z["rgb"][z["f"]].astype(np.float32).mean(1)
