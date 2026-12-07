"""r1c face / spot close-ups on a TURNED part (the gate frame), shown in the working frame (turn undone, +1 mm z).
  face:  c3_look.py face part.npz TURN who out.png [half=7]   -> grey + flat at yaw 0/+-35/+-60/+-90 (face-relative)
         and elev +35 / -35, plus (bride) the nath at 3x
  spot:  c3_look.py spot before.npz after.npz TURN out.png X Y Z [half=2.5] [yaws=0,40,-40] [elev=0]
         X Y Z in the PART frame (autocheck 'at'); before | after, grey + flat, per yaw"""
import sys, json, math
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / "color_r1"))
import rv
from PIL import Image

FACE_YAW = {"groom": -16.4, "bride": 12.7}


def load(p, turn):
    z = np.load(p); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    return z["v"].astype(float) @ R.T + [0, 0, 1.0], z["f"], z["l"], R


a = sys.argv
if a[1] == "face":
    V, F, L, R = load(a[2], float(a[3])); who = a[4]; half = float(a[6]) if len(a) > 6 else 7.0
    fr = json.load(open(H.parent / "color_r1/work/frames.json"))[who]
    p = np.asarray(fr["origin"]) + np.asarray(fr["up"]) * -0.5
    lk = rv.Look(V, F, L); tiles = []
    vv = [(0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0), (0, 35), (0, -35)]
    for dy, el in vv:
        y = FACE_YAW[who] + dy
        tiles.append(rv.label(lk.shot(p, half, y, el, 320, mode="grey")[0], f"grey y{dy:+d} e{el:+d}"))
        tiles.append(rv.label(lk.shot(p, half, y, el, 320, mode="flat")[0], f"{who} y{dy:+d} e{el:+d}"))
    if who == "bride":
        nc = np.asarray(json.load(open(H.parent / "color_r1/work/nath_v2.json"))["centres"]).mean(0)
        for dy in (0, 35):
            tiles.append(rv.label(lk.shot(nc, 2.6, FACE_YAW[who] + dy, 0, 320, mode="grey")[0], f"nath grey {dy}"))
            tiles.append(rv.label(lk.shot(nc, 2.6, FACE_YAW[who] + dy, 0, 320, mode="flat")[0], f"nath {dy}"))
    rv.grid(tiles, 6).save(a[5]); print("wrote", a[5])
else:
    turn = float(a[4]); out = a[5]
    P = np.array([float(a[6]), float(a[7]), float(a[8])]); half = float(a[9]) if len(a) > 9 else 2.5
    yaws = [float(t) for t in a[10].split(",")] if len(a) > 10 else [0.0, 40.0, -40.0]
    el = float(a[11]) if len(a) > 11 else 0.0
    rows = []
    for k, path in enumerate((a[2], a[3])):
        V, F, L, R = load(path, turn); pw = P @ R.T + [0, 0, 1.0]
        lk = rv.Look(V, F, L)
        for y in yaws:
            yy = y + turn     # part-frame yaw -> working yaw (R d = (sin(a+t), cos(a+t)))
            rows.append(rv.label(lk.shot(pw, half, yy, el, 260, mode="grey")[0], f"{'before' if k == 0 else 'after'} grey a{y:+.0f}"))
            rows.append(rv.label(lk.shot(pw, half, yy, el, 260, mode="flat")[0], f"{'before' if k == 0 else 'after'} a{y:+.0f}"))
        del lk
    rv.grid(rows, 2 * len(yaws)).save(out); print("wrote", out)
