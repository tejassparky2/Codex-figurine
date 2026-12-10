"""A3 renders (filament colours, flat-lit, plain sweep) + pause plans. gem (5) prints GOLD -> rendered gold."""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
sys.path.insert(0, "../../../scripts"); import pause_plan as PP
from PIL import Image
fz, sz = np.load("figure_a3_col.npz"), np.load("staff_a3_col.npz")
FV, FF = fz["v"], fz["f"]; FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3          # gems print gold
SV, SF = sz["v"], sz["f"]; SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3   # crescent tube gold
np.savez("staff_a3_col.npz", **{k: sz[k] for k in sz.files if k != "l"}, l=SL)
AV = np.vstack([FV, SV]); AF = np.vstack([FF, SF + len(FV)]); AL = np.r_[FL, SL]
lk = rv.Look(AV, AF, AL); out = "renders/"
rv.turnaround(lk, yaws=(0,), W=700, Hh=1500, mode="flat", title="A3 hero FRONT (gems gold) ").save(out + "a3_hero.png")
rv.turnaround(lk, yaws=(0, 90, 180, 270), W=520, Hh=1000, mode="flat", title="A3 ").save(out + "a3_turn4.png")
art = Image.open("../approved/elf_staff_art.png").convert("RGB"); hero = Image.open(out + "a3_hero.png").convert("RGB")
h = hero.height; art = art.resize((int(art.width * h / art.height), h)); sb = Image.new("RGB", (art.width + hero.width, h), "white")
sb.paste(art, (0, 0)); sb.paste(hero, (art.width, 0)); sb.save(out + "a3_art_vs_hero.png")
J = json.load(open("a3_color.json")); o = np.array(J["face_frame"]["o"])
lkf = rv.Look(FV, FF, FL); lkg = rv.Look(FV, FF, np.full(len(FF), 6, np.int16)); tiles = []
for yw in (0, 35, -35, 60, -60, 90, -90):
    im, _ = lkf.shot(o, 16, yaw=yw, elev=0, W=560, mode="flat"); tiles.append(rv.label(im, f"A3 face y{yw}"))
im, _ = lkg.shot(o, 16, yaw=0, elev=0, W=560, mode="lit"); tiles.append(rv.label(im, "A3 face grey sculpt y0"))
rv.grid(tiles, 4).save(out + "a3_face.png")
tiles = []
for yw in (0, -14):
    im, _ = lkf.shot(o, 9, yaw=yw, elev=0, W=900, mode="flat"); tiles.append(rv.label(im, f"A3 eyes y{yw} (face front ~ -14)"))
im, _ = lkg.shot(o, 9, yaw=-14, elev=0, W=900, mode="lit"); tiles.append(rv.label(im, "A3 eyes grey sculpt y-14"))
rv.grid(tiles, 3).save(out + "a3_eyes.png")
G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"]); tiles = []
for nm, t in (("lower fist", -5.3), ("upper fist", 21.0)):
    for yw in (0, 35, -60):
        im, _ = lk.shot(m + t * d, 12, yaw=yw, elev=0, W=520, mode="flat"); tiles.append(rv.label(im, f"A3 {nm} y{yw}"))
rv.grid(tiles, 3).save(out + "a3_hands.png")
lks = rv.Look(SV, SF, SL); tiles = []
for yw in (0, 90, 180, -90):
    im, _ = lks.shot(m + 45 * d, 14, yaw=yw, elev=0, W=560, mode="flat"); tiles.append(rv.label(im, f"A3 staff top y{yw}"))
for yw in (0, 90):
    im, _ = lks.shot(m + (G["t_tip"] + 5) * d, 6, yaw=yw, elev=0, W=560, mode="flat"); tiles.append(rv.label(im, f"A3 staff tip y{yw}"))
    im, _ = lks.shot(m + 27.5 * d, 6, yaw=yw, elev=0, W=560, mode="flat"); tiles.append(rv.label(im, f"A3 staff collar ring y{yw}"))
rv.grid(tiles, 4).save(out + "a3_staff.png")
rv.turnaround(lks, yaws=(0, 90), W=420, Hh=1000, mode="flat", title="A3 staff alone ").save(out + "a3_staff_alone.png")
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
json.dump({"figure": {str(k): v for k, v in res.items()}, "staff": 0}, open("pause_a3.json", "w"))
