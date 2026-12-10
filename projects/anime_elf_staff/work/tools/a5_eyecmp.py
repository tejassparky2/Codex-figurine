"""A5 eye compare: ART eye crops | A4 | A5 at the ART camera (yaw -20) and FRONT (yaw 0), flat filament colours,
both eyes; plus per-eye pairs (art | A5 y-20 | A5 y0 | A5 lit y-20). usage (cwd work/): a5_eyecmp.py [a5.npz]"""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image, ImageDraw
NPZ = sys.argv[1] if len(sys.argv) > 1 else "figure_a5.npz"
J = json.load(open("a3_color.json"))["face_frame"]; o = np.array(J["o"]); eu, ev = np.array(J["right"]), np.array(J["up"])
EJ = json.load(open("a3b_eyes.json"))["eyes"]
art = Image.open("../approved/elf_staff_art.png").convert("RGB")
def lab(im, t):
    return rv.label(im, t)
rows = []
H = 520
a_both = art.crop((280, 788, 600, 912)); a_both = a_both.resize((int(a_both.width * H / a_both.height), H), Image.LANCZOS)
rows.append(("ART (yaw ~ -20)", a_both))
looks = {}
for nm, f in (("A4", "figure_a4.npz"), ("A5", NPZ)):
    z = np.load(f); L = z["l"].astype(np.int16).copy(); L[L == 5] = 3
    looks[nm] = rv.Look(z["v"], z["f"], L)
for y in (-20, 0):
    for nm in ("A4", "A5"):
        im, _ = looks[nm].shot(o + 1.0 * ev, 10.5, yaw=y, elev=0, W=1080, Hh=520, mode="flat"); rows.append((f"{nm} flat y{y}", im))
W = max(r[1].width for r in rows); out = Image.new("RGB", (W, sum(r[1].height + 22 for r in rows)), (255, 255, 255)); yy = 0
for t, im in rows:
    ImageDraw.Draw(out).text((8, yy + 5), t, fill=(200, 0, 0)); out.paste(im, (0, yy + 22)); yy += im.height + 22
out.save("renders/a5_eyes_art_a4_a5.png")
# per eye: art crop | A4 y-20 | A5 y-20 | A5 y0 | A5 lit y-20
boxes = {"eye_L": (285, 796, 405, 905), "eye_R": (455, 798, 585, 910)}
tiles = []
for nm, e in EJ.items():
    p = o + e["iris_c_ab"][0] * eu + (e["iris_c_ab"][1] + 0.8) * ev
    ac = art.crop(boxes[nm]); ac = ac.resize((int(ac.width * 420 / ac.height), 420), Image.LANCZOS)
    row = [lab(ac, f"ART {nm}")]
    for nmm, y, mode in (("A4", -20, "flat"), ("A5", -20, "flat"), ("A5", 0, "flat"), ("A5", -20, "lit")):
        im, _ = looks[nmm].shot(p, 6.5, yaw=y, elev=0, W=460, Hh=420, mode=mode); row.append(lab(im, f"{nmm} {nm} {mode} y{y}"))
    tiles.append(row)
Wt = max(sum(t.width for t in r) for r in tiles); out = Image.new("RGB", (Wt, 420 * len(tiles)), (255, 255, 255))
for i, r in enumerate(tiles):
    x = 0
    for t in r:
        out.paste(t, (x, 420 * i)); x += t.width
out.save("renders/a5_eye_close.png"); print("ok")
