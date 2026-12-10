"""r1g renders (cameras of color_r1f/f6_hero.py and f2_renders.py): art | r1f | r1g.
  r1i_hero_art_r1f_r1g.png   hero FRONT (f6 camera)          r1i_owner_view.png  owner view, bust yaw 0 / +-20 (f2 camera)
  r1i_face_front.png         face close-up, bust front        r1i_face_y+000.png  face yaw 0 (head frame) close-up
  r1i_hero.png, r1i_turnaround.png"""
import sys
from pathlib import Path
HG = Path(__file__).resolve().parent
sys.path.insert(0, str(HG.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import rv  # noqa: E402
from PIL import Image  # noqa: E402
OUT = HG / "renders"; OUT.mkdir(exist_ok=True)


def look(p):
    z = np.load(p); return z["v"].astype(float), rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))


V, lk = look(HG / "final_r1i.npz"); _, lkf = look(HG.parent / "color_r1g/final_r1h.npz")
art = Image.open(job.JOBD / "art/bust_v2_matte_beige_v5.png").convert("RGB")


def row(ims, name):
    H = max(i.size[1] for i in ims); ims = [i.resize((int(i.size[0] * H / i.size[1]), H)) for i in ims]
    T = Image.new("RGB", (sum(i.size[0] for i in ims), H), "white"); x = 0
    for i in ims: T.paste(i, (x, 0)); x += i.size[0]
    T.save(OUT / name)


lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.03
hero = lk.shot(ctr, half, 0, 0, 1150, mode="lit", Hh=1300)[0]; hero.save(OUT / "r1i_hero.png")
herof = lkf.shot(ctr, half, 0, 0, 1150, mode="lit", Hh=1300)[0]
row([rv.label(art, "art"), rv.label(herof, "r1h"), rv.label(hero, "r1i")], "r1i_hero_art_r1f_r1g.png")
tiles = [lk.shot(ctr, half, y, 0, 1000, mode="lit", Hh=1300)[0] for y in (0, 90, 180, 270)]
row(tiles, "r1i_turnaround.png")
h = job.head(); o, U = h["origin"], h["up"]; FY = h["yaw"]
ah = art.crop((440, 40, 1010, 700))
for yy in (0.0, 20.0, -20.0):
    row([rv.label(ah, "art"), rv.label(lkf.shot(o - U * 5.0, 19.0, yy, 0, 1000, mode="lit", Hh=1250, ss=2)[0], f"r1h owner view yaw {yy:+.0f}"),
         rv.label(lk.shot(o - U * 5.0, 19.0, yy, 0, 1000, mode="lit", Hh=1250, ss=2)[0], f"r1i owner view yaw {yy:+.0f}")],
        f"r1i_owner_view_y{yy:+03.0f}.png")
af = art.crop((590, 290, 910, 610))
for nm, yy in (("front", 0.0), ("y+000", FY), ("y+035", FY + 35), ("y-035", FY - 35)):
    row([rv.label(af, "art"), rv.label(lkf.shot(o - U * 7.0, 11.5, yy, 0, 1400, mode="lit", ss=2)[0], f"r1f face {nm}"),
         rv.label(lk.shot(o - U * 7.0, 11.5, yy, 0, 1400, mode="lit", ss=2)[0], f"r1i face {nm}")], f"r1i_face_{nm}.png")
print("wrote", OUT)
