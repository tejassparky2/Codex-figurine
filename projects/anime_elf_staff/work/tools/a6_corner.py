"""A6 outer-corner close-ups (owner circles): per eye, grey | A5 flat | A6 flat at yaw 0 and -20 (+ yaw +-35 A6),
centred on the outer corner, half 3.6 mm.  usage (cwd work/): a6_corner.py"""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image
J = json.load(open("a3_color.json"))["face_frame"]; o = np.array(J["o"]); ev = np.array(J["up"]); eu = np.array(J["right"])
EJ = json.load(open("a3b_eyes.json"))["eyes"]
def lk(f):
    z = np.load(f); L = z["l"].astype(np.int16).copy(); L[L == 5] = 3; return rv.Look(z["v"], z["f"], L)
l5, l6 = lk("figure_a5.npz"), lk("figure_a6.npz")
tiles = []
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0
    p = o + (e["iris_c_ab"][0] + out * 3.8) * eu + (e["iris_c_ab"][1] + 0.4) * ev
    for y in (0, -20, 35 if nm == "eye_L" else -35):
        tiles.append(rv.label(l6.shot(p, 3.6, yaw=y, W=400, mode="grey")[0], f"clay {nm} y{y}"))
        tiles.append(rv.label(l5.shot(p, 3.6, yaw=y, W=400, mode="flat")[0], f"A5 {nm} y{y}"))
        tiles.append(rv.label(l6.shot(p, 3.6, yaw=y, W=400, mode="flat")[0], f"A6 {nm} y{y}"))
rv.grid(tiles, 9).save("renders/a6_outer_corners.png"); print("ok")
