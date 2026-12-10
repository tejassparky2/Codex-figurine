"""A18i views: front grids (4x zoom on the eye_L outer edge) for base / a18g / new, and +0/+35/+60 flat + lit for new.  python tools/a18i_view.py NEW OUTPREFIX"""
import sys, json, numpy as np
sys.path.insert(0, "tools"); import rv
from PIL import Image
G = np.load("a18i_front_grids.npy"); pal = {-1: (240, 240, 240), 0: (210, 180, 140), 1: (20, 20, 20), 2: (250, 250, 250), 3: (212, 175, 55), 5: (200, 30, 30)}
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
Y0 = float(np.degrees(np.arctan2(-en[0], -en[1]))); t = []
for g, nm in zip(G, ("base a18_eye", "a18g inset0.5", "a18i")):
    im = np.zeros(g.shape + (3,), np.uint8)
    for k, c in pal.items(): im[g == k] = c
    W = g.shape[0]; cx, cy = int(1.5 * 60 + 60 * 0.0) , W // 2           # outer edge sits ~1.5 mm right of the grid's left side... crop left-middle
    crop = Image.fromarray(im).crop((0, W // 2 - 150, 300, W // 2 + 150)).resize((600, 600), Image.NEAREST)
    t.append(rv.label(crop, nm + " front 4x (grid 60 px/mm -> 120)"))
z = np.load(sys.argv[1]); l = z["l"].astype(np.int16).copy(); l[l == 5] = 3; lk = rv.Look(z["v"], z["f"], l)
rv.grid(t, 3).save(sys.argv[2] + "_front.png"); u = []
for dy in (0, 35, 60):
    for m in ("flat", "lit"):
        im, _ = lk.shot(o - 0.4 * ev, 13.0, Y0 + dy, 0, 900, Hh=480, mode=m); u.append(rv.label(im.crop((100, 60, 480, 360)), f"y{dy:+d} {m}"))
rv.grid(u, 6).save(sys.argv[2] + "_yaw.png"); print("ok")
