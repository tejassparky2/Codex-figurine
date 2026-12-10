"""A3d renders (filament colours, flat-lit, plain sweep) + pause plans. gem (5) prints GOLD -> rendered gold."""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
sys.path.insert(0, "../../../scripts"); import pause_plan as PP
from PIL import Image
fz, sz = np.load("figure_a3d.npz"), np.load("staff_a3b_col.npz")
FV, FF = fz["v"], fz["f"]; FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3          # gems print gold
SV, SF = sz["v"], sz["f"]; SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3   # crescent tube gold
pass  # staff file is not rewritten in A3b
AV = np.vstack([FV, SV]); AF = np.vstack([FF, SF + len(FV)]); AL = np.r_[FL, SL]
lk = rv.Look(AV, AF, AL); out = "renders/"
rv.turnaround(lk, yaws=(0,), W=700, Hh=1500, mode="flat", title="A3d hero FRONT (gems gold) ").save(out + "a3d_hero.png")
rv.turnaround(lk, yaws=(0, 90, 180, 270), W=520, Hh=1000, mode="flat", title="A3d ").save(out + "a3d_turn4.png")
art = Image.open("../approved/elf_staff_art.png").convert("RGB"); hero = Image.open(out + "a3d_hero.png").convert("RGB")
h = hero.height; art = art.resize((int(art.width * h / art.height), h)); sb = Image.new("RGB", (art.width + hero.width, h), "white")
sb.paste(art, (0, 0)); sb.paste(hero, (art.width, 0)); sb.save(out + "a3d_art_vs_hero.png")
J = json.load(open("a3_color.json")); o = np.array(J["face_frame"]["o"])
lkf = rv.Look(FV, FF, FL); lkg = rv.Look(FV, FF, np.full(len(FF), 6, np.int16)); tiles = []
for yw in (0, 35, -35, 60, -60, 90, -90):
    im, _ = lkf.shot(o, 16, yaw=yw, elev=0, W=560, mode="flat"); tiles.append(rv.label(im, f"A3d face y{yw}"))
im, _ = lkg.shot(o, 16, yaw=0, elev=0, W=560, mode="lit"); tiles.append(rv.label(im, "A3d face grey sculpt y0"))
rv.grid(tiles, 4).save(out + "a3d_face.png")
tiles = []
for yw in (0, -14):
    im, _ = lkf.shot(o, 9, yaw=yw, elev=0, W=900, mode="flat"); tiles.append(rv.label(im, f"A3d eyes y{yw} (face front ~ -14)"))
im, _ = lkg.shot(o, 9, yaw=-14, elev=0, W=900, mode="lit"); tiles.append(rv.label(im, "A3d eyes grey sculpt y-14"))
rv.grid(tiles, 3).save(out + "a3d_eyes.png")
# pause plans
NAMES = ["skin", "black", "white", "gold", "silver", "red"]; res = {}
V = FV.astype(float); F = FF.astype(np.int64)
for deg in (-45.0, 0.0):
    rng, lo, hi = PP.slot_ranges(PP.tilt(V, deg), F, FL)
    rng = {k: dict(q, z=q['core_z'], gaps=[g for g in q['gaps'] if g[0] >= q['core_z'][0] and g[1] <= q['core_z'][1]]) for k, q in rng.items()}
    plan = PP.assign_heads_min_pauses(rng, 4, 0.3)
    if plan is None:
        res[deg] = "NO PLAN"; print(deg, "NO PLAN"); continue
    nst, _ = PP.count_stops(plan); res[deg] = nst
    print(f"figure @ {deg:+.0f}: colours {[NAMES[k] for k in sorted(rng)]}, STOPS {nst}")
print("staff colours", sorted(set(NAMES[k] for k in np.unique(SL))), "-> 2 heads, 0 stops")
json.dump({"figure": {str(k): v for k, v in res.items()}, "staff": 0}, open("pause_a3d.json", "w"))
# A3b eye close-ups per eye, face-front yaw (-14), coloured | grey sculpt, same camera
EJ = json.load(open("a3b_eyes.json")); eu_ = np.array(J["face_frame"]["right"]); ev_ = np.array(J["face_frame"]["up"])
tiles = []
for nm in ("eye_L", "eye_R"):
    a_, b_ = EJ["eyes"][nm]["iris_c_ab"]; p = o + a_ * eu_ + b_ * ev_
    for yw in (-14, 21, -49):
        im, _ = lkf.shot(p, 6.5, yaw=yw, elev=0, W=560, mode="flat"); tiles.append(rv.label(im, f"A3d {nm} y{yw}"))
        im, _ = lkg.shot(p, 6.5, yaw=yw, elev=0, W=560, mode="lit"); tiles.append(rv.label(im, f"A3d {nm} grey y{yw}"))
rv.grid(tiles, 4).save(out + "a3d_eye_close.png")
tiles = []
for yw in (-14, 21, -49, 46, -74):
    im, _ = lkf.shot(o, 16, yaw=yw, elev=0, W=560, mode="flat"); tiles.append(rv.label(im, f"A3d face y{yw}"))
    im, _ = lkg.shot(o, 16, yaw=yw, elev=0, W=560, mode="lit"); tiles.append(rv.label(im, f"A3d grey y{yw}"))
rv.grid(tiles, 4).save(out + "a3d_face_vs_sculpt.png")
# staff close-up (staff unchanged since A3b): top third, 4 yaws
lks = rv.Look(SV, SF, SL); zc = SV[:, 2]; top = SV[zc > np.quantile(zc, 0.7)]; cen = top.mean(0); hf = float(np.ptp(top, 0).max()) * 0.6 + 2
tiles = []
for yw in (0, 90, 180, 270):
    im, _ = lks.shot(cen, hf, yaw=yw, elev=0, W=560, mode="flat"); tiles.append(rv.label(im, f"A3d staff top y{yw}"))
rv.grid(tiles, 4).save(out + "a3d_staff_close.png")
print("renders done")
