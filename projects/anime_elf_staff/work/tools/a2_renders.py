"""A2 renders: figure turn, fist cut-aways, staff print pose, assembled (D-flat in magenta to check it is hidden)."""
import json, math, sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image
G = json.load(open("a2_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
fz, sz = np.load("figure_a2.npz"), np.load("staff_a2.npz")
FV, FF, FL = fz["v"], fz["f"], fz["l"].astype(np.int16).copy(); FL[fz["kind"] == 8] = 0
SV, SF, SL = sz["v"], sz["f"], sz["l"].astype(np.int16).copy()
c = SV[SF].mean(1); e = np.cross(SV[SF[:, 1]] - SV[SF[:, 0]], SV[SF[:, 2]] - SV[SF[:, 0]]); n = e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
flat = (sz["kind"] == 7) & (n @ U > 0.99)
out = "renders/"
# 1 figure turn
lk = rv.Look(FV, FF, FL); a = rv.turnaround(lk, yaws=(0, 45, 90, 180, 270), W=420, Hh=900, mode="lit"); a.save(out + "a2_figure_turn.png")
# 2 assembled: front, 3/4, side, back (flat magenta)
AV = np.vstack([FV, SV]); AF = np.vstack([FF, SF + len(FV)]); SLm = SL.copy(); SLm[flat] = 8
AL = np.r_[FL, SLm]
lk = rv.Look(AV, AF, AL); a = rv.turnaround(lk, yaws=(0, 35, -35, 90, 180, 270), W=420, Hh=900, mode="lit", title="assembled flat=magenta "); a.save(out + "a2_assembled_check.png")
AL2 = np.r_[FL, SL]; lk.set_labels(AL2); a = rv.turnaround(lk, yaws=(0, 35), W=600, Hh=1000, mode="lit", title="assembled "); a.save(out + "a2_assembled.png")
# 3 fist cut-aways: drop figure faces on the +B side of the axis plane (d, U), look along -B
cf = FV[FF].mean(1); keep = ((cf - m) @ B) < 0
yaw = math.degrees(math.atan2(B[0], B[1]))         # camera direction = +B looks at the cut face from the +B side
lk = rv.Look(FV, FF[keep], FL[keep]); tiles = []
for nm, t in (("lower fist", -5.3), ("upper fist", 21.0)):
    p = m + t * d
    for mode in ("lit", "grey"):
        im, _ = lk.shot(p, 11, yaw=yaw + 180, elev=0, W=520, mode=mode); tiles.append(rv.label(im, f"{nm} cut-away {mode}"))
lkf = rv.Look(FV, FF, FL)
for nm, t in (("lower fist", -5.3), ("upper fist", 21.0)):
    p = m + t * d
    for yw in (0, 90):
        im, _ = lkf.shot(p, 11, yaw=yw, elev=0, W=520, mode="lit"); tiles.append(rv.label(im, f"{nm} y{yw}"))
rv.grid(tiles, 4).save(out + "a2_fists.png")
# 4 staff print pose
pz = np.load("staff_print.npz"); PV = pz["v"]; PL = pz["l"].astype(np.int16).copy()
pc = PV[pz["f"]].mean(1); pe = np.cross(PV[pz["f"][:, 1]] - PV[pz["f"][:, 0]], PV[pz["f"][:, 2]] - PV[pz["f"][:, 0]])
pn = pe[:, 2] / np.maximum(np.linalg.norm(pe, axis=1), 1e-12); PL[(pz["kind"] == 7) & (pn < -0.99)] = 8
lk = rv.Look(PV, pz["f"], PL); ctr = (PV.min(0) + PV.max(0)) / 2; tiles = []
for yw, el, t in ((0, 0, "side (plate at bottom)"), (0, 89, "top"), (0, -89, "from below: flat magenta")):
    im, _ = lk.shot(ctr, 74, yaw=yw, elev=el, W=900, Hh=420, mode="lit"); tiles.append(rv.label(im, "staff print pose " + t))
rv.grid(tiles, 1).save(out + "a2_staff_print.png")
print("renders written:", "a2_figure_turn a2_assembled a2_assembled_check a2_fists a2_staff_print")
