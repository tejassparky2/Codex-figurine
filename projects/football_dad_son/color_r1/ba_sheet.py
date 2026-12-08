"""before / after crops of the six mid-round review items (coordinator 2026-12-08): BEFORE = the renders of the
first coloured npz (work/clean_turn.png crops, dad_face2, boy_face2, clean_dadwatch, clean_ball, c_boots,
c_bootback), AFTER = the same object on the final exported mesh (final/football_dad_son.npz, turned back).
usage: ba_sheet.py final.npz turn_deg out_dir"""
import sys
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, rv, json
from PIL import Image, ImageDraw

src, turn, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
W_ = "projects/football_dad_son/color_r1/work/"
z = np.load(src); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn))
V = V @ np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]]).T + np.array([0, 0, 1.0])   # intake frame (soles: z - 1)
lk = rv.Look(V, F, L)
fr = json.load(open(W_ + "frames.json"))["person1"]
pd = np.asarray(fr["origin"]) + np.asarray(fr["up"]) * 1.0


def row(items, W):
    return rv.grid([rv.label(lk.shot(p, h, y, e, W, mode=m)[0], t) for t, p, h, y, e, m in items], len(items))


def pair(name, before, after):
    b = Image.open(W_ + before).convert("RGB")
    w = max(b.size[0], after.size[0])
    b = b.resize((w, int(b.size[1] * w / b.size[0]))); a = after.resize((w, int(after.size[1] * w / after.size[0])))
    im = Image.new("RGB", (w, b.size[1] + a.size[1] + 40), "white"); d = ImageDraw.Draw(im)
    d.text((6, 4), f"{name}: BEFORE ({before})", fill=(200, 0, 0)); im.paste(b, (0, 20))
    d.text((6, b.size[1] + 22), f"{name}: AFTER (final 3MF mesh)", fill=(0, 120, 0)); im.paste(a, (0, b.size[1] + 40))
    im.save(f"{out}/ba_{name}.png")


pair("1_dad_boots", "c_boots.png", rv.grid([
    rv.label(lk.shot((-58.0, -30.0, 12.0), 16, y, 0, 450, mode=m)[0], f"front boot {m} y{y}")
    for m in ("lit", "grey") for y in (0, -35, 35)] + [
    rv.label(lk.shot((-40.0, 45.0, 25.0), 18, y, 0, 450, mode="lit")[0], f"back boot y{y}") for y in (90, 180, 135)], 3))
pair("2_3_dad_brows_eyes", "dad_face2.png", row([(f"dad y{y}", pd, 9, y, 0, "lit") for y in (0, -35, 35)], 500))
pair("4_boy_mouth", "boy_face2.png", row([(f"boy mouth y{y}", (27.5, -30.0, 126.0), 6, y, 0, "lit")
                                          for y in (0, -35, 35, -60, 60)], 400))
pair("5_watches", "clean_dadwatch.png", rv.grid(
    [rv.label(lk.shot((-39.5, -43.0, 77.0), 9, y, 0, 450, mode=m)[0], f"dad watch {m} y{y}")
     for m in ("lit", "grey") for y in (0, -35, 35)] +
    [rv.label(lk.shot((1.0, -14.0, 68.0), 8, y, 0, 450, mode="lit")[0], f"boy watch y{y}") for y in (0, -35, 35)], 3))
pair("6_ball", "clean_ball.png", row([(f"ball y{y}", (53.4, -14.5, 76.8), 16, y, 0, "lit") for y in (0, -60, 60)], 450))
print("before/after ->", out)
