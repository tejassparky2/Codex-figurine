"""color_r1b: boy forehead/fringe GREY clay close-up at 60 px/mm (yaw 0 / -35 / +35 / above-front), before vs after.
usage: look_fringe_grey.py before.npz after.npz out.png"""
import sys
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, rv
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
rows = []
for path in sys.argv[1:3]:
    z = np.load(path); V = z["v"].astype(float) @ Rz.T + np.array([0, 0, 1.0])
    lk = rv.Look(V, z["f"].astype(np.int64), z["l"].astype(np.int16))
    rows.append(rv.grid([rv.label(lk.shot((26.4, -31.0, 147.0), 6.0, y, e, 720, mode="grey")[0], f"{path.split('/')[-1]} grey y{y} e{e}")
                         for y, e in ((0, 0), (-35, 0), (35, 0), (0, 30))], 4))
from PIL import Image
im = Image.new("RGB", (rows[0].size[0], rows[0].size[1] * 2), "white"); im.paste(rows[0], (0, 0)); im.paste(rows[1], (0, rows[0].size[1]))
im.save(sys.argv[3])
