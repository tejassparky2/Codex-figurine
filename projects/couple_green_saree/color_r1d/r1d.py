"""r1d shared helpers: load/save turned parts in the WORKING frame (turn undone, +1 mm z = color_r1/work/frames.json
frame), face-frame cameras, crop sheets.  Labels 0 skin 1 black 2 white 3 gold 4 green 5 red (6 grey, 7 blue debug)."""
import sys, json, math
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
JOBD = H.parent
ROOT = H.parents[2]
for p in (ROOT, ROOT / "scripts", JOBD / "color_r1", JOBD / "color_r1" / "face"):
    sys.path.insert(0, str(p))
import rv, ffcam  # noqa
TURN = {"groom": -75.0, "bride": -30.0}
FACE_YAW = {"groom": -16.4, "bride": 12.7}
SKIN, BLACK, WHITE, GOLD, GREEN, RED = range(6)


def rot(turn):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])


def load(path, who):
    """-> dict with all arrays; 'V' = working-frame vertices (float64)."""
    z = dict(np.load(path))
    z["V"] = z["v"].astype(float) @ rot(TURN[who]).T + [0, 0, 1.0]
    return z


def to_part(Vw, who):
    return (np.asarray(Vw, float) - [0, 0, 1.0]) @ rot(TURN[who])


def save(path, z, who):
    out = {k: v for k, v in z.items() if k != "V"}
    if "V" in z:
        out["v"] = to_part(z["V"], who).astype(z["v"].dtype)
    np.savez(path, **out)


def frame(who):
    return ffcam.frame(who)


def face_shots(lk, who, views, half=6.0, W=420, ab=(0.0, 0.5), modes=("grey", "flat"), tag=""):
    o, eu, ev, en, _ = frame(who)
    tiles = []
    for (y, e) in views:
        c = ffcam.cam(o, eu, ev, en, ab, half, W, yaw=y, elev=e, fov_deg=4.0)
        for m in modes:
            tiles.append(rv.label(ffcam.shot(lk, c, mode=m), f"{tag}{m} y{y:+d} e{e:+d}"))
    return tiles


FACE_VIEWS = [(0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0), (0, 35), (0, -35)]
