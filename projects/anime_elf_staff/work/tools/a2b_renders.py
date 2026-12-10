"""A2b renders: fist close-ups lit (front, 3/4, side) + cut-aways, assembled 6 views (D-flat magenta), staff print pose."""
import json, math, sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
G = json.load(open("a2b_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
fz, sz = np.load("figure_a2b_1m.npz"), np.load("staff_a2b.npz")
FV, FF, FL = fz["v"], fz["f"], fz["l"].astype(np.int16).copy()
SV, SF, SL = sz["v"], sz["f"], sz["l"].astype(np.int16).copy()
e = np.cross(SV[SF[:, 1]] - SV[SF[:, 0]], SV[SF[:, 2]] - SV[SF[:, 0]]); n = e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
flat = (sz["kind"] == 7) & (n @ U > 0.99)
out = "renders/"
AV = np.vstack([FV, SV]); AF = np.vstack([FF, SF + len(FV)]); SLm = SL.copy(); SLm[flat] = 8
lk = rv.Look(AV, AF, np.r_[FL, SLm]); a = rv.turnaround(lk, yaws=(0, 35, -35, 90, 180, 270), W=420, Hh=900, mode="lit", title="A2b assembled flat=magenta "); a.save(out + "a2b_assembled_check.png")
tiles = []
for nm, t in (("lower fist", -5.3), ("upper fist", 21.0)):
    p = m + t * d
    for yw in (0, 35, 90, -90):
        im, _ = lk.shot(p, 11, yaw=yw, elev=0, W=520, mode="lit"); tiles.append(rv.label(im, f"A2b {nm} y{yw} (staff in, flat magenta)"))
lkf = rv.Look(FV, FF, FL)
for nm, t in (("lower fist", -5.3), ("upper fist", 21.0)):
    p = m + t * d
    for yw in (0, 35, 90):
        im, _ = lkf.shot(p, 11, yaw=yw, elev=0, W=520, mode="lit"); tiles.append(rv.label(im, f"A2b {nm} y{yw} figure only"))
    cf = FV[FF].mean(1); keep = ((cf - m) @ B) < 0; yaw = math.degrees(math.atan2(B[0], B[1]))
    im, _ = rv.Look(FV, FF[keep], FL[keep]).shot(p, 11, yaw=yaw + 180, elev=0, W=520, mode="lit"); tiles.append(rv.label(im, f"A2b {nm} cut-away"))
rv.grid(tiles, 4).save(out + "a2b_fists.png")
pz = np.load("staff_print_a2b.npz"); PV = pz["v"]; PL = pz["l"].astype(np.int16).copy()
pe = np.cross(PV[pz["f"][:, 1]] - PV[pz["f"][:, 0]], PV[pz["f"][:, 2]] - PV[pz["f"][:, 0]])
pn = pe[:, 2] / np.maximum(np.linalg.norm(pe, axis=1), 1e-12); PL[(pz["kind"] == 7) & (pn < -0.99)] = 8
lk = rv.Look(PV, pz["f"], PL); ctr = (PV.min(0) + PV.max(0)) / 2; tiles = []
for yw, el, t in ((0, 0, "side (plate at bottom)"), (90, 0, "end (plate at bottom)"), (0, 89, "top"), (0, -89, "from below: flat magenta")):
    im, _ = lk.shot(ctr, 74, yaw=yw, elev=el, W=900, Hh=420, mode="lit"); tiles.append(rv.label(im, "A2b staff print pose " + t))
rv.grid(tiles, 1).save(out + "a2b_staff_print.png")
print("renders: a2b_assembled_check a2b_fists a2b_staff_print")
