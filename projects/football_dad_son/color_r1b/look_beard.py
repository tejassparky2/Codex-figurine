"""color_r1b: dad beard, grey clay + colour, BEFORE (row 1-2) vs AFTER (row 3-4) at yaw 0 / -35 / +35 / -60 / +60 / -90
/ below (el -35) in his face frame, art crop first.  usage: look_beard.py before.npz after.npz out.png"""
import sys
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
import numpy as np, rv, ffcam
from PIL import Image
o, eu, ev, en, _ = ffcam.frame("person1")
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
VIEWS = [(0, 0), (-35, 0), (35, 0), (-60, 0), (60, 0), (-90, 0), (0, -35)]
W = 500
art = Image.open("projects/football_dad_son/approved/football_v1_aurasr4x.jpg").convert("RGB")
Wa, Ha = art.size
a = art.crop((int(Wa * 0.33), int(Ha * 0.17), int(Wa * 0.53), int(Ha * 0.31))); a = a.resize((W, int(a.size[1] * W / a.size[0])))
a = a.crop((0, 0, W, W)) if a.size[1] >= W else a
rows = []
for path in sys.argv[1:3]:
    z = np.load(path); V = z["v"].astype(float) @ Rz.T + np.array([0, 0, 1.0])
    lk = rv.Look(V, z["f"].astype(np.int64), z["l"].astype(np.int16))
    for mode in ("grey", "lit"):
        tiles = [a.copy()]
        for y, e in VIEWS:
            im = ffcam.shot(lk, ffcam.cam(o, eu, ev, en, (0.0, -18.5), 8.0, W, yaw=y, elev=e), mode=mode)
            im = im if isinstance(im, Image.Image) else Image.fromarray(im)
            tiles.append(rv.label(im, f"{path.split('/')[-1][:14]} {mode} y{y} e{e}"))
        rows.append(rv.grid(tiles, len(tiles)))
out = Image.new("RGB", (rows[0].size[0], sum(r.size[1] for r in rows)), "white")
yy = 0
for r in rows:
    out.paste(r, (0, yy)); yy += r.size[1]
out.save(sys.argv[3])
