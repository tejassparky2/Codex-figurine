"""color_r1b: boy fringe + teeth, grey clay vs colour at yaw 0 / -35 / +35 / -60 / +60 and below (intake frame; rv yaw
convention), art crop first.  usage: look_boy.py turned.npz out.png"""
import sys
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, rv
from PIL import Image
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
z = np.load(sys.argv[1]); V = z["v"].astype(float) @ Rz.T + np.array([0, 0, 1.0])
lk = rv.Look(V, z["f"].astype(np.int64), z["l"].astype(np.int16))
art = Image.open("projects/football_dad_son/approved/football_v1_aurasr4x.jpg").convert("RGB")
Wa, Ha = art.size
W = 450
VIEWS = [(0, 0), (-35, 0), (35, 0), (-60, 0), (60, 0), (0, -35)]
rows = []
for nm, p, half, crop in (("fringe", (26.4, -31.0, 144.5), 9.0, (0.60, 0.09, 0.80, 0.22)),
                          ("teeth", (27.5, -30.0, 126.0), 5.0, (0.65, 0.265, 0.77, 0.325))):
    a = art.crop((int(Wa * crop[0]), int(Ha * crop[1]), int(Wa * crop[2]), int(Ha * crop[3]))).resize((W, W))
    for mode in ("grey", "lit"):
        tiles = [a.copy()]
        for y, e in VIEWS:
            tiles.append(rv.label(lk.shot(p, half, y, e, W, mode=mode)[0], f"{nm} {mode} y{y} e{e}"))
        rows.append(rv.grid(tiles, len(tiles)))
out = Image.new("RGB", (rows[0].size[0], sum(r.size[1] for r in rows)), "white")
yy = 0
for r in rows:
    out.paste(r, (0, yy)); yy += r.size[1]
out.save(sys.argv[2])
