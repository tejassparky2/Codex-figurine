"""color_r1b: dad hairline / sideburns / brows (grey clay vs colour, yaw 0 / +-35 / +-60 / +-90 / below, 50 px/mm at the
head) + front / back turnaround next to the art.  usage: look_hair.py turned.npz out_dir"""
import sys, json
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, rv
from PIL import Image
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
z = np.load(sys.argv[1]); V = z["v"].astype(float) @ Rz.T + np.array([0, 0, 1.0]); out = sys.argv[2]
lk = rv.Look(V, z["f"].astype(np.int64), z["l"].astype(np.int16))
fr = json.load(open("projects/football_dad_son/color_r1/work/frames.json"))["person1"]
o = np.asarray(fr["origin"]); up = np.asarray(fr["up"])
VIEWS = [(0, 0), (-35, 0), (35, 0), (-60, 0), (60, 0), (-90, 0), (90, 0), (0, -35)]
rows = []
for nm, p, half in (("dad hairline+brows", o + up * 6.0, 12.0), ("dad sideburn L", o + up * 2.0 + np.array([-11.0, 4.0, 0]), 9.0),
                    ("dad sideburn R", o + up * 2.0 + np.array([11.0, 4.0, 0]), 9.0)):
    for mode in ("grey", "lit"):
        rows.append(rv.grid([rv.label(lk.shot(p, half, y, e, 600, mode=mode)[0], f"{nm} {mode} y{y} e{e}") for y, e in VIEWS], len(VIEWS)))
im = Image.new("RGB", (rows[0].size[0], sum(r.size[1] for r in rows)), "white"); yy = 0
for r in rows:
    im.paste(r, (0, yy)); yy += r.size[1]
im.save(f"{out}/r1b_dad_hair_edges.png")
tt = rv.turnaround(lk, yaws=(0, 180), W=900, Hh=1000, mode="lit", title="r1b ")
art = Image.open("projects/football_dad_son/approved/football_v1.jpg").convert("RGB")
a = art.resize((int(art.size[0] * tt.size[1] / art.size[1]), tt.size[1]))
im = Image.new("RGB", (tt.size[0] + a.size[0], tt.size[1]), "white"); im.paste(a, (0, 0)); im.paste(tt, (a.size[0], 0))
im.save(f"{out}/r1b_turnaround_front_back.png")
