"""v3 (r5) owner review renders, from s8_renders.py (paths and numbers only). LIT filament colours, plain background.
  r5_hero_front.png  straight FRONT, assembled (saint + serpent + pot + seat-base)
  r5_turnaround.jpg  front / right / back / left, one locked lens
  r5_back_vs_ref.jpg back yaw 180 next to input/ref_real_temple_photo.jpg (and the v3 back art)
  r5_face.jpg        face yaw 0 / +-35 / +-60 colour + clay + art crop
  r5_lap.jpg         lap hands yaw 0 / +-35 / +-60 / el 45 colour + clay
  r5_parts.jpg       each part lit at 0/90/180/270, glue faces cyan
usage: r5_renders.py PREFIX [parts=saint,serpent,pot,base]"""
import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
from PIL import Image
rv.GREY = 7
import os
pre = sys.argv[1]; OUT = "../renders/"; TAG = os.environ.get("TAG", "r5")
P = sys.argv[2].split(",") if len(sys.argv) > 2 else ["saint", "serpent", "pot", "base"]
D = {}
for p in P:
    z = np.load(f"{pre}_{p}.npz"); D[p] = (z["v"], z["f"].astype(np.int64), z["l"].astype(np.int16), z["cap"].astype(bool) if "cap" in z.files else np.zeros(len(z["f"]), bool))
Vs, Fs, Ls = [], [], []; off = 0
for p in P:
    V, F, L, _ = D[p]; Vs.append(V); Fs.append(F + off); Ls.append(L); off += len(V)
V = np.vstack(Vs); F = np.vstack(Fs); L = np.concatenate(Ls)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX)
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
hero, _ = lk.shot(ctr, half, 0, 0, 1100, mode="lit", Hh=1300); hero.save(OUT + f"{TAG}_hero_front.png")
t = rv.turnaround(lk, yaws=(0, 90, 180, 270), W=600, Hh=860, mode="lit", centre=ctr, half=half, title=f"{TAG} ")
t.save(OUT + f"{TAG}_turnaround.jpg", quality=93)
art = Image.open("../../approved/saint_optionA_pot.png").convert("RGB")
a = art.resize((int(art.size[0] * hero.size[1] / art.size[1]), hero.size[1]))
im = Image.new("RGB", (a.size[0] + hero.size[0], hero.size[1]), "white"); im.paste(a, (0, 0)); im.paste(hero, (a.size[0], 0))
rv.label(im, f"approved art (colours) | model {TAG} at 150 mm, filament colours (lit)"); im.save(OUT + f"{TAG}_art_vs_model.jpg", quality=93)
bk = lk.shot(ctr, half, 180, 0, 800, mode="lit", Hh=1000)[0]
ims = [Image.open("../../input/ref_real_temple_photo.jpg").convert("RGB"), Image.open("../../approved/saint_coils_v3_back.png").convert("RGB")]
ims = [r.resize((int(r.size[0] * 1000 / r.size[1]), 1000)) for r in ims] + [bk]
im = Image.new("RGB", (sum(r.size[0] for r in ims), 1000), "white"); x = 0
for r in ims: im.paste(r, (x, 0)); x += r.size[0]
rv.label(im, f"temple photo | approved v3 back art | model {TAG} back yaw 180 (lit)"); im.save(OUT + f"{TAG}_back_vs_ref.jpg", quality=92)
hc = np.array(eval(sys.argv[3]) if len(sys.argv) > 3 else [-0.25, -6, 114.0], float); tiles = []
for y in (0, 35, -35, 60, -60):
    tiles.append(rv.label(lk.shot(hc, 11.5, y, 0, 520, mode="lit")[0], f"colour yaw{y:+d}"))
for y in (0, 35, -35, 60, -60):
    tiles.append(rv.label(lk.shot(hc, 11.5, y, 0, 520, mode="grey")[0], f"grey clay yaw{y:+d}"))
ec = hc + [0, 0, 3.7]
for y in (0, 35, -35, 60, -60):
    tiles.append(rv.label(lk.shot(ec, 5.0, y, 0, 520, mode="lit")[0], f"eyes 2.3x yaw{y:+d}"))
fc = art.crop((int(art.size[0] * 0.38), int(art.size[1] * 0.15), int(art.size[0] * 0.62), int(art.size[1] * 0.38))).resize((520, 520))
tiles += [rv.label(fc, "art")] + [Image.new("RGB", (520, 520), "white")] * 4
rv.grid(tiles, 5).save(OUT + f"{TAG}_face.jpg", quality=93)
lc = np.array(eval(sys.argv[4]) if len(sys.argv) > 4 else [0, -14, 55], float); tiles = []
for y, el in ((0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (0, 45)):
    tiles.append(rv.label(lk.shot(lc, 9.0, y, el, 480, mode="lit")[0], f"lap yaw{y:+d} el{el}"))
for y, el in ((0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (0, 45)):
    tiles.append(rv.label(lk.shot(lc, 9.0, y, el, 480, mode="grey")[0], f"clay yaw{y:+d} el{el}"))
rv.grid(tiles, 6).save(OUT + f"{TAG}_lap.jpg", quality=93)
HX = list(pal.PREVIEW_HEX) + ["#20D0D0"]; tiles = []
for p in P:
    Vp, Fp, Lp, cap = D[p]; L2 = Lp.copy(); L2[cap] = len(pal.PREVIEW_HEX)
    k = rv.Look(Vp, Fp, L2, HX)
    lo2, hi2 = Vp.min(0), Vp.max(0); c = (lo2 + hi2) / 2; h = float(max(hi2[2] - lo2[2], max(hi2[0] - lo2[0], hi2[1] - lo2[1]) * 520 / 420)) / 2 * 1.08
    tiles += [rv.label(k.shot(c, h, y, 0, 420, mode="lit", Hh=520)[0], f"{p} y{y} (glue cyan)") for y in (0, 90, 180, 270)]
rv.grid(tiles, 4).save(OUT + f"{TAG}_parts.jpg", quality=92)
print(f"wrote {TAG}_hero_front.png, _turnaround, _art_vs_model, _back_vs_ref, _face, _lap, _parts")
