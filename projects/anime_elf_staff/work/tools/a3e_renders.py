"""A3e renders: the a3d render code (hero front + eye close-ups), prefixed a3e_. gem (5) prints GOLD."""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
NPZ = sys.argv[1] if len(sys.argv) > 1 else "figure_a3e.npz"; PFX = sys.argv[2] if len(sys.argv) > 2 else "a3e"
fz, sz = np.load(NPZ), np.load("staff_a3b_col.npz")
FV, FF = fz["v"], fz["f"]; FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
SV, SF = sz["v"], sz["f"]; SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3
AV = np.vstack([FV, SV]); AF = np.vstack([FF, SF + len(FV)]); AL = np.r_[FL, SL]
out = "renders/"
if "eyes_only" not in sys.argv:
    lk = rv.Look(AV, AF, AL)
    rv.turnaround(lk, yaws=(0,), W=700, Hh=1500, mode="flat", title=f"{PFX.upper()} hero FRONT (gems gold) ").save(out + f"{PFX}_hero.png")
J = json.load(open("a3_color.json")); o = np.array(J["face_frame"]["o"])
lkf = rv.Look(FV, FF, FL); lkg = rv.Look(FV, FF, np.full(len(FF), 6, np.int16))
EJ = json.load(open("a3b_eyes.json")); eu_ = np.array(J["face_frame"]["right"]); ev_ = np.array(J["face_frame"]["up"])
tiles = []
for nm in ("eye_L", "eye_R"):
    a_, b_ = EJ["eyes"][nm]["iris_c_ab"]; p = o + a_ * eu_ + b_ * ev_
    for yw in (-14, 21, -49):
        im, _ = lkf.shot(p, 6.5, yaw=yw, elev=0, W=560, mode="flat"); tiles.append(rv.label(im, f"{PFX.upper()} {nm} y{yw}"))
        im, _ = lkg.shot(p, 6.5, yaw=yw, elev=0, W=560, mode="lit"); tiles.append(rv.label(im, f"{PFX.upper()} {nm} grey y{yw}"))
rv.grid(tiles, 4).save(out + f"{PFX}_eye_close.png")
print("renders done")
