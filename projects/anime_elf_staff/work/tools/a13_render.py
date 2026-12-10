import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
NPZ = sys.argv[1]
fz, sz = np.load(NPZ), np.load("staff_a5.npz")
FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3
lk = rv.Look(np.vstack([fz["v"], sz["v"]]), np.vstack([fz["f"], sz["f"] + len(fz["v"])]), np.r_[FL, SL])
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
lk.shot(o - 3.0 * ev, 17, yaw=0, elev=0, W=1100, Hh=900, mode="lit")[0].save("renders/a13_face_front.png")
EJ = json.load(open("a3b_eyes.json"))["eyes"]; tiles = []
for nm, e in EJ.items():
    ic = e["iris_c_ab"]; p = o + ic[0] * eu + ic[1] * ev + 0.5 * en
    for y in (-35, 0, 35):
        tiles.append(rv.label(lk.shot(p, 6.0, yaw=y, elev=0, W=720, Hh=560, mode="lit")[0], f"A13 {nm} yaw {y}  (60 px/mm)"))
rv.grid(tiles, 3).save("renders/a13_eye_close_dbg.png"); print("ok")
