"""A2c renders: fist sheet (staff in: y0/35/90/-90; figure only: y0/35/90 + cut-away), assembled 6 views with the key
tab + notch in magenta (hidden check), key close-ups, staff print pose.   python a2c_renders.py"""
import json, math, sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
G = json.load(open("a2c_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
fz, sz = np.load("figure_a2c.npz"), np.load("staff_a2c.npz")
FV, FF, FL = fz["v"], fz["f"], fz["l"].astype(np.int16).copy()
SV, SF, SL = sz["v"], sz["f"], sz["l"].astype(np.int16).copy()
FLm = FL.copy(); FLm[fz["kind"] == 8] = 8
sc = SV[SF].mean(1) - m; srr = np.linalg.norm(sc - np.outer(sc @ d, d), axis=1)
KA = np.radians(G["tab"]["angle_deg"]); UK = np.cos(KA) * U + np.sin(KA) * B; BK = np.cross(d, UK); NT = G["notch"]
inn = (sz["kind"] == 8) & ((sc @ UK) > NT["r0"] - 0.05) & ((sc @ UK) < NT["r1"] + 0.02) & (np.abs(sc @ BK) < NT["half_w"] + 0.02) & ((sc @ d) < G["t_seat"] + NT["h"] + 0.02)
SLm = SL.copy(); SLm[inn] = 8
out = "renders/"
AV = np.vstack([FV, SV]); AF = np.vstack([FF, SF + len(FV)])
lk = rv.Look(AV, AF, np.r_[FLm, SLm]); a = rv.turnaround(lk, yaws=(0, 35, -35, 90, 180, 270), W=420, Hh=900, mode="lit", title="A2c assembled key=magenta "); a.save(out + "a2c_assembled_check.png")
tiles = []
for nm, t in (("lower fist", -5.3), ("upper fist", 21.0)):
    p = m + t * d
    for yw in (0, 35, 90, -90):
        im, _ = lk.shot(p, 11, yaw=yw, elev=0, W=520, mode="lit"); tiles.append(rv.label(im, f"A2c {nm} y{yw} (staff in, key magenta)"))
lkf = rv.Look(FV, FF, FLm)
for nm, t in (("lower fist", -5.3), ("upper fist", 21.0)):
    p = m + t * d
    for yw in (0, 35, 90):
        im, _ = lkf.shot(p, 11, yaw=yw, elev=0, W=520, mode="lit"); tiles.append(rv.label(im, f"A2c {nm} y{yw} figure only"))
    cf = FV[FF].mean(1); keep = ((cf - m) @ B) < 0; yaw = math.degrees(math.atan2(B[0], B[1]))
    im, _ = rv.Look(FV, FF[keep], FLm[keep]).shot(p, 11, yaw=yaw + 180, elev=0, W=520, mode="lit"); tiles.append(rv.label(im, f"A2c {nm} cut-away"))
rv.grid(tiles, 4).save(out + "a2c_fists.png")
# key close-ups: figure only from above/behind (tab), staff underside (notch), assembled at the seat
tiles = []; ps = m + G["t_seat"] * d
for yw, el in ((0, 40), (180, 40), (90, 20), (-90, 20)):
    im, _ = lkf.shot(ps, 6, yaw=yw, elev=el, W=520, mode="lit"); tiles.append(rv.label(im, f"A2c landing + tab figure only y{yw} e{el}"))
lks = rv.Look(SV, SF, SLm)
for yw, el in ((0, -40), (180, -40)):
    im, _ = lks.shot(ps, 6, yaw=yw, elev=el, W=520, mode="lit"); tiles.append(rv.label(im, f"A2c staff collar + notch y{yw} e{el}"))
for yw, el in ((0, 0), (180, 0)):
    im, _ = lk.shot(ps, 6, yaw=yw, elev=el, W=520, mode="lit"); tiles.append(rv.label(im, f"A2c seat assembled y{yw}"))
rv.grid(tiles, 4).save(out + "a2c_key.png")
pz = np.load("staff_print_a2c.npz"); PV = pz["v"]; PL = pz["l"].astype(np.int16).copy()
lk = rv.Look(PV, pz["f"], PL); ctr = (PV.min(0) + PV.max(0)) / 2; tiles = []
for yw, el, t in ((0, 0, "side (plate at bottom)"), (90, 0, "end (plate at bottom)"), (0, 89, "top"), (0, -89, "from below")):
    im, _ = lk.shot(ctr, 74, yaw=yw, elev=el, W=900, Hh=420, mode="lit"); tiles.append(rv.label(im, "A2c staff print pose " + t))
rv.grid(tiles, 1).save(out + "a2c_staff_print.png")
print("renders: a2c_assembled_check a2c_fists a2c_key a2c_staff_print")
