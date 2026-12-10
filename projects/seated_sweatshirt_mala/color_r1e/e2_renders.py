"""color_r1e e2 renders (= color_r1d/d2_renders.py, reference row = r1d) + owner view, brow ends, curls.
color_r1c review renders (= color_r1b/b2_renders.py + grey | r1b | r1c face close-ups at 50 px/mm, r1b rows in eyes).
color_r1b review renders = color_r1/s8_renders.py with the r1 fixes: turnaround tiles 1000 px wide (no shoulder crop),
face close-ups at 50 px/mm as separate files, brows/moustache/eyes zooms next to the art. As-printed preview colours
(rv.HEXPV: Matte Beige #C1A084, Black, Pure White, Red), flat light, no AO, plain background.
  <P>_hero.png, <P>_turnaround.png, <P>_art_vs_model.png, <P>_face_vs_art.png
  <P>_face_sheet.png          grey | colour at face yaw + 0, +-35, +-60, +-90, 180, 35 above / below (overview, 21 px/mm)
  <P>_face_y<yaw>_e<el>.png   colour, 50 px/mm (32 x 32 mm field), same views
  <P>_eyes.png                art eye band | colour / grey at yaw 0, +-35 (80 px/mm); also the bust-front (yaw 0 world)
  <P>_brows_mouth.png         art | model brows and moustache, face yaw and bust front, 50 px/mm
usage: b2_renders.py model.npz [prefix=r1b]"""
import sys
from pathlib import Path
HB = Path(__file__).resolve().parent
sys.path.insert(0, str(HB.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import rv  # noqa: E402
from PIL import Image  # noqa: E402

src = sys.argv[1] if len(sys.argv) > 1 else str(HB / "final_r1e.npz"); P = sys.argv[2] if len(sys.argv) > 2 else "r1e"
OUT = HB / "renders"; OUT.mkdir(exist_ok=True)
z = np.load(src); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
lk = rv.Look(V, F, L)
zb = np.load(HB.parent / "color_r1d/final_r1d.npz")
lkb = rv.Look(zb["v"].astype(float), zb["f"].astype(np.int64), zb["l"].astype(np.int16))
h = job.head(); o, U, R = h["origin"], h["up"], h["right"]; FY = h["yaw"]
art = Image.open(job.JOBD / "art/bust_v2_matte_beige_v5.png").convert("RGB")
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.03

hero, _ = lk.shot(ctr, half, 0, 0, 1150, mode="lit", Hh=1300)
hero.save(OUT / f"{P}_hero.png")
t = rv.turnaround(lk, yaws=(0, 90, 180, 270), W=1000, Hh=1100, mode="lit", centre=ctr, half=half, title=f"{P} ")
t.save(OUT / f"{P}_turnaround.png")
a = art.resize((int(art.size[0] * hero.size[1] / art.size[1]), hero.size[1]))
im = Image.new("RGB", (a.size[0] + hero.size[0], hero.size[1]), "white"); im.paste(a, (0, 0)); im.paste(hero, (a.size[0], 0))
rv.label(im, f"art (v2 matte beige) | model {P}, as printed"); im.save(OUT / f"{P}_art_vs_model.png")

pf = o - U * 4.0
views = ((0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0), (180, 0), (0, 35), (0, -35))
tiles = []
for dy, el in views:
    y = FY + dy
    tiles.append(rv.label(lk.shot(pf, 27, y, el, 420, mode="grey")[0], f"grey yaw{dy:+d} el{el:+d}"))
    tiles.append(rv.label(lk.shot(pf, 27, y, el, 420, mode="lit")[0], f"colour yaw{dy:+d} el{el:+d}"))
    big = lk.shot(o - U * 2.0, 16, y, el, 1600, mode="lit", ss=2)[0]
    gr = lk.shot(o - U * 2.0, 16, y, el, 1600, mode="grey", ss=2)[0]
    ob = lkb.shot(o - U * 2.0, 16, y, el, 1600, mode="lit", ss=2)[0]
    tri = Image.new("RGB", (4800, 1600), "white")
    for i_, (t_, nm_) in enumerate(((gr, "grey sculpt"), (ob, "r1d"), (big, P))):
        tri.paste(rv.label(t_, f"{nm_} face yaw{dy:+d} el{el:+d} (50 px/mm)"), (1600 * i_, 0))
    tri.save(OUT / f"{P}_face_y{dy:+04d}_e{el:+03d}.png")
rv.grid(tiles, 4).save(OUT / f"{P}_face_sheet.png")

s = art.size[0] / 1254
ac = art.crop((int(625 * s), int(330 * s), int(850 * s), int(440 * s))).resize((900, 440))
tiles = [rv.label(ac, "art")]
pe = o + U * 0.3
for nm, yy in (("face yaw+0", FY), ("face yaw+35", FY + 35), ("face yaw-35", FY - 35), ("BUST FRONT (world yaw 0)", 0.0)):
    tiles.append(rv.label(lk.shot(pe, 11, yy, 0, 1800, mode="lit", Hh=880, ss=2)[0].resize((900, 440)), f"colour {nm}"))
    tiles.append(rv.label(lk.shot(pe, 11, yy, 0, 1800, mode="grey", Hh=880, ss=2)[0].resize((900, 440)), f"grey {nm}"))
    tiles.append(rv.label(lkb.shot(pe, 11, yy, 0, 1800, mode="lit", Hh=880, ss=2)[0].resize((900, 440)), f"r1d {nm}"))
rv.grid(tiles, 1).save(OUT / f"{P}_eyes.png")

# brows + moustache vs art
ab = art.crop((int(600 * s), int(300 * s), int(900 * s), int(420 * s))).resize((1000, 400))
am = art.crop((int(620 * s), int(470 * s), int(820 * s), int(570 * s))).resize((1000, 500))
tiles = [rv.label(ab, "art brows")]
for nm, yy in (("face yaw", FY), ("bust front", 0.0)):
    tiles.append(rv.label(lk.shot(o + U * 3.5, 4.0, yy, 0, 1000, mode="lit", Hh=400, ss=2)[0], f"brows {nm}"))
    tiles.append(rv.label(lk.shot(o + U * 3.5, 4.0, yy, 0, 1000, mode="grey", Hh=400, ss=2)[0], f"grey brows {nm}"))
    tiles.append(rv.label(lkb.shot(o + U * 3.5, 4.0, yy, 0, 1000, mode="lit", Hh=400, ss=2)[0], f"r1d brows {nm}"))
tiles.append(rv.label(am, "art moustache"))
mo = h["mouth"]; pm = 0.5 * (np.asarray(mo["left"]) + np.asarray(mo["right"])) + U * 1.5
for nm, yy in (("face yaw", FY), ("bust front", 0.0)):
    tiles.append(rv.label(lk.shot(pm, 5.0, yy, 0, 1000, mode="lit", Hh=500, ss=2)[0], f"moustache {nm}"))
    tiles.append(rv.label(lk.shot(pm, 5.0, yy, 0, 1000, mode="grey", Hh=500, ss=2)[0], f"grey {nm}"))
rv.grid(tiles, 1).save(OUT / f"{P}_brows_mouth.png")

fc = art.crop((int(560 * s), int(250 * s), int(900 * s), int(660 * s))).resize((680, 820))
mf = lk.shot(o - U * 7.0, 25, FY, 0, 680, mode="lit", Hh=820)[0]
im = Image.new("RGB", (1360, 820), "white"); im.paste(fc, (0, 0)); im.paste(mf, (680, 0))
rv.label(im, f"art | model {P} (face yaw)"); im.save(OUT / f"{P}_face_vs_art.png")
# nape close-up: back of the neck
pn = np.array([ctr[0], hi[1] - 15.0, 0.0]); bk = V[(V[:, 1] > ctr[1] + 15)]
tiles = []
for yy, el in ((180, 0), (150, 0), (210, 0), (180, -30), (120, 0), (240, 0)):
    tiles.append(rv.label(lk.shot(np.array([ctr[0], ctr[1], 70.0]), 22, yy, el, 900, mode="lit", ss=2)[0], f"nape yaw{yy} el{el}"))
rv.grid(tiles, 3).save(OUT / f"{P}_nape.png")
print("wrote renders to", OUT)

# ---- r1e extras: the owner's view (bust front, like owner_r1d_view.jpg), each brow end and each moustache curl
# grey | r1d | r1e, world yaw 0 / +-35 (50-100 px/mm)
tiles = []
for yy in (0.0, 20.0, -20.0):
    for lk_, md, nm in ((lk, "grey", "grey"), (lkb, "lit", "r1d"), (lk, "lit", P)):
        tiles.append(rv.label(lk_.shot(o - U * 5.0, 19.0, yy, 0, 1000, mode=md, Hh=1250, ss=2)[0], f"{nm} owner view (bust yaw {yy:+.0f})"))
rv.grid(tiles, 3).save(OUT / f"{P}_owner_view.png")
c = V[F].mean(1); q = c - o; a = q @ h["right"]; b = q @ U; K = z["kind"].astype(np.int64)
a_mid = 0.82
pts = {}
for k, nm in ((2, "brow"), (3, "curl")):
    for sg, sd in ((-1, "img_left"), (1, "img_right")):
        m = (K == k) & (L == 1) & (sg * (a - a_mid) > 0)
        u = np.abs(a[m] - a_mid)
        ends = (("tail" if k == 2 else "tip", u > u.max() - 0.8),) + ((("inner", u < u.min() + 0.8),) if k == 2 else ())
        for en_, mm in ends:
            pts[f"{nm}_{sd}_{en_}"] = c[m][mm].mean(0)
tiles = []
for nm, p in pts.items():
    for yy in (0.0, 35.0, -35.0):
        for lk_, md, lab in ((lk, "grey", "grey"), (lkb, "lit", "r1d"), (lk, "lit", P)):
            tiles.append(rv.label(lk_.shot(p, 3.0, yy, 0, 300, mode=md, ss=2)[0], f"{nm} {lab} yaw{yy:+.0f}"))
    rv.grid(tiles[-9:], 3).save(OUT / f"{P}_{nm}.png")
rv.grid([t_ for i_, t_ in enumerate(tiles) if (i_ // 3) % 3 == 0], 3).save(OUT / f"{P}_ends_bust_front.png")
print("extras", list(pts))
