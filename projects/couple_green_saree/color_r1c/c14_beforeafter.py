"""r1c before/after crops of every r1b autocheck leak (>= 0.5 mm2) and every r1c final finding >= 0.5 mm2, from the gate
view that found it: r1b paint | r1c paint | r1c grey sculpt.  Part frame in, shown in the working frame.
usage: c14_beforeafter.py WHO TURN r1b.npz final.npz r1b_autocheck.json final_autocheck.json out.png"""
import sys, json, math
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / "color_r1"))
import rv
from PIL import ImageDraw

who, turn = sys.argv[1], float(sys.argv[2])
c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
N = ["skin", "black", "white", "gold", "green", "red"]


def look(p):
    z = np.load(p)
    return rv.Look(z["v"].astype(float) @ R.T + [0, 0, 1.0], z["f"], z["l"])


spots = []
for tag, f in (("r1b", sys.argv[5]), ("final", sys.argv[6])):
    for x in json.load(open(f))["rounds"][0]:
        if x["kind"] in ("island", "strand", "contact") and x["area_mm2"] >= 0.5:
            yaw = float(x["view"].split("_")[0][1:])
            if not any(np.linalg.norm(np.subtract(x["at"], q["at"])) < 0.6 for q in spots):
                spots.append(dict(x, src=tag, yaw=yaw))
lb, la = look(sys.argv[3]), look(sys.argv[4])
tiles = []
for k, x in enumerate(spots):
    pw = np.asarray(x["at"]) @ R.T + [0, 0, 1.0]
    yw = x["yaw"] + turn
    ims = [lb.shot(pw, 2.4, yw, 0, 240, mode="flat")[0], la.shot(pw, 2.4, yw, 0, 240, mode="flat")[0],
           la.shot(pw, 2.4, yw, 0, 240, mode="grey")[0]]
    for im, t in zip(ims, ("r1b", "r1c", "grey")):
        ImageDraw.Draw(im).ellipse((95, 95, 145, 145), outline=(255, 0, 255), width=2)
        rv.label(im, f"{k} {t} {x['kind']} {N[x['from']]}>{N[x['to']]} {x['area_mm2']:.2f} a{x['yaw']:+.0f} ({x['src']})")
        tiles.append(im)
rv.grid(tiles, 6).save(sys.argv[7])
print("wrote", sys.argv[7], len(spots), "spots")
for k, x in enumerate(spots):
    print(k, x["src"], x["kind"], N[x["from"]], N[x["to"]], round(x["area_mm2"], 2), x["at"], x["view"])
