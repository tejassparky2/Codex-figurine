"""color_r1 review renders (renders only: no export, no slice).  As-printed preview colours (rv.HEXPV: Matte Beige
#C1A084, Black, Pure White, Red), lit without shadows/AO on the renderer's plain light background.
  <P>_hero.png            straight front (yaw 0), the whole bust
  <P>_turnaround.png      front / right / back / left, ONE locked lens (same centre, same half-height)
  <P>_art_vs_model.png    art/bust_v2_matte_beige_v5.png | hero, same height
  <P>_face.png            grey clay | colour at the face's own yaw + 0, +-35, +-60, +-90, 180, and 35 deg above / below
  <P>_eyes.png            both eyes close (grey | colour) at face yaw 0 / +-35 + the art crop
  <P>_mala.png            mala close-ups (colour | grey) round the front, sides and from below
  <P>_face_vs_art.png     art face crop | model face at the art's view
usage: s8_renders.py model.npz [prefix=r1]"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job
import rv
from PIL import Image

src = sys.argv[1]; P = sys.argv[2] if len(sys.argv) > 2 else "r1"
OUT = job.H / "renders"
z = np.load(src); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
lk = rv.Look(V, F, L)
h = job.head(); o, U, R = h["origin"], h["up"], h["right"]; FY = h["yaw"]
art = Image.open(job.JOBD / "art/bust_v2_matte_beige_v5.png").convert("RGB")
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.03

hero, _ = lk.shot(ctr, half, 0, 0, 1100, mode="lit", Hh=1300)
hero.save(OUT / f"{P}_hero.png")
t = rv.turnaround(lk, yaws=(0, 90, 180, 270), W=560, Hh=1000, mode="lit", centre=ctr, half=half, title=f"{P} ")
t.save(OUT / f"{P}_turnaround.png")
a = art.resize((int(art.size[0] * hero.size[1] / art.size[1]), hero.size[1]))
im = Image.new("RGB", (a.size[0] + hero.size[0], hero.size[1]), "white"); im.paste(a, (0, 0)); im.paste(hero, (a.size[0], 0))
rv.label(im, "art (v2 matte beige) | model r1, as printed"); im.save(OUT / f"{P}_art_vs_model.png")

pf = o - U * 4.0
tiles = []
for dy, el in ((0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0), (180, 0), (0, 35), (0, -35)):
    y = FY + dy
    tiles.append(rv.label(lk.shot(pf, 27, y, el, 420, mode="grey")[0], f"grey yaw{dy:+d} el{el:+d}"))
    tiles.append(rv.label(lk.shot(pf, 27, y, el, 420, mode="lit")[0], f"colour yaw{dy:+d} el{el:+d}"))
rv.grid(tiles, 4).save(OUT / f"{P}_face.png")

# eyes: art crop (eyes band of the v5 art) + model
s = art.size[0] / 1254
ac = art.crop((int(625 * s), int(330 * s), int(850 * s), int(440 * s))).resize((900, 440))
tiles = [rv.label(ac, "art")]
pe = o + U * 0.3
for dy in (0, 35, -35):
    tiles.append(rv.label(lk.shot(pe, 11, FY + dy, 0, 900, mode="lit", Hh=440)[0], f"colour yaw{dy:+d}"))
    tiles.append(rv.label(lk.shot(pe, 11, FY + dy, 0, 900, mode="grey", Hh=440)[0], f"grey yaw{dy:+d}"))
rv.grid(tiles, 1).save(OUT / f"{P}_eyes.png")

mj = json.load(open(job.W / "mala.json"))
C = np.array([b["c"] for b in mj["beads"]]) if isinstance(mj["beads"][0], dict) else np.array(mj["beads"])[:, :3]
mc = C.mean(0); mh = float(max(np.ptp(C[:, 0]), np.ptp(C[:, 2]))) / 2 + 4
tiles = []
for y, el in ((0, 0), (35, 0), (-35, 0), (70, 0), (-70, 0), (0, -35), (0, 35), (25, -20)):
    tiles.append(rv.label(lk.shot(mc, mh, y, el, 520, mode="lit")[0], f"mala yaw{y:+d} el{el:+d}"))
    tiles.append(rv.label(lk.shot(mc, mh, y, el, 520, mode="grey")[0], "grey"))
rv.grid(tiles, 4).save(OUT / f"{P}_mala.png")

fc = art.crop((int(560 * s), int(250 * s), int(900 * s), int(660 * s))).resize((680, 820))
mf = lk.shot(o - U * 7.0, 25, FY, 0, 680, mode="lit", Hh=820)[0]
im = Image.new("RGB", (1360, 820), "white"); im.paste(fc, (0, 0)); im.paste(mf, (680, 0))
rv.label(im, "art | model r1 (face yaw)"); im.save(OUT / f"{P}_face_vs_art.png")
print("wrote", [f"{P}_{k}.png" for k in ("hero", "turnaround", "art_vs_model", "face", "eyes", "mala", "face_vs_art")])
