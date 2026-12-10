"""A5 renders: circles before/after (art crop | A4 | A5 at the art camera yaw -20 and front, lit, + 2 side views),
eye side sheet (grey + flat at yaw 0/-20/+-35/+-60), hero V1 front lit.  usage (cwd work/): a5_renders.py"""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image, ImageDraw
def load(fig, st):
    fz, sz = np.load(fig), np.load(st)
    FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
    SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3
    AV = np.vstack([fz["v"], sz["v"]]); AF = np.vstack([fz["f"], sz["f"] + len(fz["v"])])
    return rv.Look(AV, AF, np.r_[FL, SL]), AV
lk4, AV4 = load("figure_a4.npz", "staff_a3b_col.npz")
lk5, AV5 = load("figure_a5.npz", "staff_a5.npz")
P = json.load(open("a5_points.json"))
J = json.load(open("a3_color.json"))["face_frame"]; o = np.array(J["o"]); ev = np.array(J["up"])
art = Image.open("../approved/elf_staff_art.png").convert("RGB")
T = 300
rows = [("1 orb", P["orb"]["p"], 7, (130, 430, 270, 570), [(180, 0), (-20, -40)]),
        ("2 ribbon", P["ribbon"]["p"], 10, (110, 640, 270, 1080), [(35, 0), (-60, 0)]),
        ("3 eyes", (o + 1.0 * ev).tolist(), 10.5, (280, 788, 600, 912), [(35, 0), (-35, 0)]),
        ("4 cuff", P["cuff"]["p"], 8, (270, 1020, 420, 1170), [(35, 0), (-60, 0)]),
        ("5 shoulder button", [16.111, -2.195, 76.038], 6, (505, 1060, 590, 1135), [(-60, 0), (-91, 9)])]
out = []
for nm, p, h, box, extra in rows:
    ac = art.crop(box); ac = ac.resize((max(int(ac.width * T / ac.height), 60), T), Image.LANCZOS)
    tiles = [rv.label(ac, f"ART {nm}")]
    for tag, lk in (("A4", lk4), ("A5", lk5)):
        for y in (-20, 0):
            tiles.append(rv.label(lk.shot(p, h, yaw=y, elev=0, W=T, mode="lit")[0], f"{tag} {nm} y{y}"))
    tiles = [tiles[0], tiles[1], tiles[3], tiles[2], tiles[4]]
    for y, e_ in extra:
        tiles.append(rv.label(lk5.shot(p, h, yaw=y, elev=e_, W=T, mode="lit")[0], f"A5 {nm} y{y} e{e_}"))
    out.append(tiles)
Wt = max(sum(t.width for t in r) for r in out); img = Image.new("RGB", (Wt, T * len(out)), (255, 255, 255))
for i, r in enumerate(out):
    x = 0
    for t in r:
        img.paste(t, (x, T * i)); x += t.width
img.save("renders/a5_circles_before_after.png")
# eye sides: grey + flat, both eyes
EJ = json.load(open("a3b_eyes.json"))["eyes"]; eu = np.array(J["right"])
tiles = []
for nm, e in EJ.items():
    pe = o + e["iris_c_ab"][0] * eu + (e["iris_c_ab"][1] + 0.6) * ev
    for mode in ("grey", "flat"):
        for y in (0, -20, 35, -35, 60, -60):
            tiles.append(rv.label(lk5.shot(pe, 7, yaw=y, elev=0, W=320, mode=mode)[0], f"A5 {nm} {mode} y{y}"))
rv.grid(tiles, 6).save("renders/a5_eye_sides.png")
lo, hi = AV5.min(0), AV5.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
lk5.shot(c, half, yaw=0, elev=0, W=1000, mode="lit", Hh=1800)[0].save("renders/a5_hero_v1.png")
lk5.shot(c, half, yaw=-20, elev=0, W=1000, mode="lit", Hh=1800)[0].save("renders/a5_hero_v1_y-20.png")
print("ok")
