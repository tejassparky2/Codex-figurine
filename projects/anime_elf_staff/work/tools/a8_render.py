import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
NPZ = sys.argv[1] if len(sys.argv) > 1 else "figure_a8.npz"; OUTP = sys.argv[2] if len(sys.argv) > 2 else "renders/a8_face_front.png"
fz, sz = np.load(NPZ), np.load("staff_a5.npz")
FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3
AV = np.vstack([fz["v"], sz["v"]]); AF = np.vstack([fz["f"], sz["f"] + len(fz["v"])])
lk = rv.Look(AV, AF, np.r_[FL, SL])
J = json.load(open("a3_color.json"))["face_frame"]; o = np.array(J["o"]); ev = np.array(J["up"])
lk.shot(o - 3.0 * ev, 17, yaw=0, elev=0, W=1100, Hh=900, mode="lit")[0].save(OUTP); print("ok", OUTP)
