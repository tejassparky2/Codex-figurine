"""A7 renders (from a6_renders.py): eye sides (grey | flat at yaw 0/-20/+-35/+-60, both eyes, as a5_eye_sides), eye overlay (flat colour +
the clay relief outline from the a6 hmap in red, front and y-20, both eyes), hero V1, eye close (art | A5 | A6).
usage (cwd work/): a6_renders.py [figure_a7.npz]"""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
NPZ = sys.argv[1] if len(sys.argv) > 1 else "figure_a7.npz"
def load(fig, st="staff_a5.npz"):
    fz, sz = np.load(fig), np.load(st)
    FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
    SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3
    AV = np.vstack([fz["v"], sz["v"]]); AF = np.vstack([fz["f"], sz["f"] + len(fz["v"])])
    return rv.Look(AV, AF, np.r_[FL, SL]), AV
lk6, AV6 = load(NPZ)
J = json.load(open("a3_color.json"))["face_frame"]; o = np.array(J["o"]); ev = np.array(J["up"]); eu = np.array(J["right"])
EJ = json.load(open("a3b_eyes.json"))["eyes"]
tiles = []
for nm, e in EJ.items():
    pe = o + e["iris_c_ab"][0] * eu + (e["iris_c_ab"][1] + 0.6) * ev
    for mode in ("grey", "flat"):
        for y in (0, -20, 35, -35, 60, -60):
            tiles.append(rv.label(lk6.shot(pe, 7, yaw=y, elev=0, W=320, mode=mode)[0], f"A7 {nm} {mode} y{y}"))
rv.grid(tiles, 6).save("renders/a7_eye_sides.png")
# overlay: relief outline (all relief in the window, a6 hmap) projected into the flat shots
tiles = []
for nm, e in EJ.items():
    g = np.load(f"a6/hm_{nm}.npz"); P = g["P"]; RM = np.load(f"a6/a7rm_{nm}.npy")
    edge = RM ^ ndi.binary_erosion(RM); pts = P[edge]; pts = pts[np.isfinite(pts).all(1)]
    pe = o + e["iris_c_ab"][0] * eu + (e["iris_c_ab"][1] + 0.6) * ev
    for y in (0, -20):
        im, cam = lk6.shot(pe, 7.2, yaw=y, elev=0, W=900, mode="flat")
        ids, _ = lk6.ids(pe, 7.2, yaw=y, elev=0, W=900)
        q = cam.project(pts); dr = ImageDraw.Draw(im)
        for x_, y_ in q[:, :2]:
            if 0 <= x_ < 900 and 0 <= y_ < 900:
                im.putpixel((int(x_), int(y_)), (255, 0, 0))
        tiles.append(rv.label(im, f"A7 {nm} flat y{y} + clay relief outline (red)"))
rv.grid(tiles, 2).save("renders/a7_eye_overlay.png")
lo, hi = AV6.min(0), AV6.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
lk6.shot(c, half, yaw=0, elev=0, W=1000, mode="lit", Hh=1800)[0].save("renders/a7_hero_v1.png")
# eye close: art | A5 flat y-20 | A6 flat y-20 | A6 flat y0 | A6 lit y-20
lk5, _ = load("figure_a6.npz")
art = Image.open("../approved/elf_staff_art.png").convert("RGB")
boxes = {"eye_L": (285, 796, 405, 905), "eye_R": (455, 798, 585, 910)}
rows = []
for nm, e in EJ.items():
    p = o + e["iris_c_ab"][0] * eu + (e["iris_c_ab"][1] + 0.8) * ev
    ac = art.crop(boxes[nm]); ac = ac.resize((int(ac.width * 420 / ac.height), 420), Image.LANCZOS)
    row = [rv.label(ac, f"ART {nm}")]
    for tag, lk, y, mode in (("A6", lk5, -20, "flat"), ("A7", lk6, -20, "flat"), ("A6", lk5, 0, "flat"), ("A7", lk6, 0, "flat"), ("A7", lk6, -20, "lit")):
        im, _ = lk.shot(p, 6.5, yaw=y, elev=0, W=460, Hh=420, mode=mode); row.append(rv.label(im, f"{tag} {nm} {mode} y{y}"))
    rows.append(row)
Wt = max(sum(t.width for t in r) for r in rows); out = Image.new("RGB", (Wt, 420 * len(rows)), (255, 255, 255))
for i, r in enumerate(rows):
    x = 0
    for t in r:
        out.paste(t, (x, 420 * i)); x += t.width
out.save("renders/a7_eye_close.png"); print("ok")
# face front at the owner's framing (hero front, face crop: both eyes, brows, nose, mouth)
pf = o + 0.0 * eu - 3.0 * ev
lk6.shot(pf, 17, yaw=0, elev=0, W=1100, Hh=900, mode="lit")[0].save("renders/a7_face_front.png")
lk5.shot(pf, 17, yaw=0, elev=0, W=1100, Hh=900, mode="lit")[0].save("renders/a7_face_front_A6.png")
print("face ok")
