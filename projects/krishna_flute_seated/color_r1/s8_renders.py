"""krishna color_r1 review renders (renders only), copied from seated_sweatshirt_mala/color_r1/s8_renders.py and
adapted: filament preview colours (rv.HEXPV: Apricot, Black, white, silk gold #D4AF37, Yellow, Grass Green), lit without
shadows on the plain light background.
  r1_turnaround.jpg     front / right / back / left, ONE locked lens
  r1_face_vs_art.jpg    art face crop | grey clay | colour at face yaw 0 / +-35
  r1_face.jpg           grey | colour at face yaw 0, +-35, +-60, +-90, 180, 35 above / below
  r1_feather_variants.jpg  feather close-ups A (gold ring + black centre) | B (gold ring + Light Blue / Royal Blue)
  r1_jewellery.jpg      necklaces, bangles, armlets, anklet, rings, earrings, crown (colour | grey)
usage: s8_renders.py model.npz"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0] + "/tools")
import numpy as np, job
import rv
from PIL import Image

src = sys.argv[1]
OUT = job.H / "renders"
z = np.load(src); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
lk = rv.Look(V, F, L)
h = job.head(); o, U, R = h["origin"], h["up"], h["right"]; FY = h["yaw"]
art = Image.open(job.JOBD / "approved/krishna_notilak.png").convert("RGB")
art_t = Image.open(job.JOBD / "input/krishna_art.jpg").convert("RGB")
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.03
t = rv.turnaround(lk, yaws=(0, 90, 180, 270), W=1000, Hh=1200, mode="lit", centre=ctr, half=half, title="r1 ")
t.convert("RGB").save(OUT / "r1_turnaround.jpg", quality=90)
# face vs art: art crop (the tilak art, eyes + forehead + beard), clay, colour
fc = art_t.crop((440, 180, 800, 560)).resize((640, 676))
pf = o - U * 2.0
tiles = [rv.label(fc, "art (input, with tilak)")]
for dy in (0, 35, -35):
    tiles.append(rv.label(lk.shot(pf, 17, FY + dy, 0, 640, mode="grey", Hh=676)[0], f"clay yaw{dy:+d}"))
    tiles.append(rv.label(lk.shot(pf, 17, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"colour yaw{dy:+d}"))
rv.grid(tiles[:1] + tiles[1:3] + [rv.label(Image.new("RGB", (640, 676), "white"), "")] + tiles[3:], 3).convert("RGB").save(OUT / "r1_face_vs_art.jpg", quality=90)
tiles = []
for dy, el in ((0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0), (180, 0), (0, 35), (0, -35)):
    tiles.append(rv.label(lk.shot(pf, 24, FY + dy, el, 460, mode="grey")[0], f"grey yaw{dy:+d} el{el:+d}"))
    tiles.append(rv.label(lk.shot(pf, 24, FY + dy, el, 460, mode="lit")[0], f"colour yaw{dy:+d} el{el:+d}"))
rv.grid(tiles, 4).convert("RGB").save(OUT / "r1_face.jpg", quality=88)
# feather variants: the centre faces (work/feather_centre.npy is per BASE face -> map through parent)
cen0 = np.load(job.W / "feather_centre.npy")
par = z["parent"].astype(np.int64) if "parent" in z.files else None
cen = cen0[par] if par is not None and len(par) == len(F) else np.zeros(len(F), bool)
_cf = job.W / "feather_centre_final.npy"
if _cf.exists() and len(np.load(_cf)) == len(F):
    cen = np.load(_cf)
fp = np.array([5.5, -4.0, 117.0])
tiles = []
LB = L.copy(); LB[cen & (L == job.BLACK)] = 7
for nm, lab_, hexes in (("A: gold ring + black centre", L, rv.HEXPV),
                        ("B1: + Light Blue #7FB2E5", LB, rv.HEXPV[:7] + ["#7FB2E5"] + rv.HEXPV[8:]),
                        ("B2: + Royal Blue #01387B", LB, rv.HEXPV[:7] + ["#01387B"] + rv.HEXPV[8:])):
    lk2 = rv.Look(V, F, lab_, hexes)
    for y, el in ((0, 0), (30, 10), (-30, 10)):
        tiles.append(rv.label(lk2.shot(fp, 11, y, el, 520, mode="lit")[0], f"{nm} y{y}"))
    del lk2
art_f = art.crop((600, 0, 800, 180)).resize((520, 468))
tiles.append(rv.label(art_f.resize((520, 520)), "art feather"))
rv.grid(tiles, 3).convert("RGB").save(OUT / "r1_feather_variants.jpg", quality=90)
# jewellery close-ups
spots = [("necklaces", [2, -12, 52], 18, 0, 0), ("necklaces low", [3, -12, 36], 14, 0, 20), ("R wrist + ring", [-17, -16, 73], 10, 20, 0),
         ("L wrist bangles", [17, -18, 45], 10, -30, 0), ("R armlet", [-33, -4, 62], 10, 60, 0), ("L armlet", [35, -2, 57], 10, -60, 0),
         ("anklet", [-16, -24, 15], 10, 0, 15), ("R earring", [-21, 2, 80], 8, 80, 0), ("L earring", [12, 2, 81], 8, -60, 0),
         ("crown front", [-3, -8, 107], 18, 0, 0), ("flute", [10, -14, 60], 20, -20, 0), ("back waist", [0, 22, 32], 18, 180, 0)]
tiles = []
for nm, p, hh, y, el in spots:
    tiles.append(rv.label(lk.shot(np.array(p, float), hh, y, el, 420, mode="lit")[0], nm))
    tiles.append(rv.label(lk.shot(np.array(p, float), hh, y, el, 420, mode="grey")[0], "clay"))
rv.grid(tiles, 6).convert("RGB").save(OUT / "r1_jewellery.jpg", quality=88)
print("renders done")
