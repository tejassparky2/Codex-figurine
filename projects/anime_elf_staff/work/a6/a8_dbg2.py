import sys, json, numpy as np
sys.path.insert(0, "tools"); import rv
from PIL import Image
NPZ = sys.argv[1]; OUT = sys.argv[2]
z = np.load(NPZ); L = z["l"].astype(np.int16).copy(); L[L == 5] = 3
lk = rv.Look(z["v"], z["f"], L)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; tiles = []
for nm, e in EJ.items():
    ic = np.array(e["iris_c_ab"]); out = -1.0 if nm == "eye_L" else 1.0
    for side, da in (("inner", -out * 3.2), ("outer", out * 3.6)):
        p = o + (ic[0] + da) * eu + (ic[1] + 0.3) * ev + 0.5 * en
        for mode in ("grey", "flat"):
            tiles.append(rv.label(lk.shot(p, 3.2, yaw=0, elev=0, W=360, mode=mode)[0], f"{nm} {side} {mode}"))
rv.grid(tiles, 4).save(OUT); print("ok")
