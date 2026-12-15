"""krishna r1d review renders (lit, filament colours, plain light background):
 r1d_hero_front.png, r1d_turnaround.jpg (front/right/back/left, one locked lens), r1d_face_vs_art.jpg (art | r1c | r1d
 at yaw 0 / +35 / -35 + chin yaw 0 / -35), r1d_beads.jpg (r1c | r1d at 60 px/mm), r1d_sides.jpg (r1c | r1d head yaw
 +-60 / +-90).  python s8d_renders.py MESH [OUTDIR]"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
from pathlib import Path
import numpy as np, r, rv
from PIL import Image
mesh = sys.argv[1]; OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "renders"); OUT.mkdir(exist_ok=True)
zc = np.load(r.WB / "krishna_r1c.npz"); zd = np.load(mesh)
lkc = rv.Look(zc["v"].astype(float), zc["f"].astype(np.int64), zc["l"].astype(np.int16))
V = zd["v"].astype(float); lkd = rv.Look(V, zd["f"].astype(np.int64), zd["l"].astype(np.int16))
o, U, FY = r.O, r.EV, r.h["yaw"]
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.03
img, _ = lkd.shot(ctr, half, 0, 0, 1400, mode="lit", Hh=1600); img.convert("RGB").save(OUT / "r1d_hero_front.png")
t = rv.turnaround(lkd, yaws=(0, 90, 180, 270), W=1000, Hh=1200, mode="lit", centre=ctr, half=half, title="r1d ")
t.convert("RGB").save(OUT / "r1d_turnaround.jpg", quality=90)
art_t = Image.open(r.job.JOBD / "input/krishna_art.jpg").convert("RGB")
fc = rv.label(art_t.crop((440, 180, 800, 560)).resize((640, 676)), "art (input, with tilak)")
ac = rv.label(art_t.crop((540, 380, 740, 520)).resize((640, 448)).crop((0, 0, 640, 448)).resize((640, 676)), "art chin")
pf = o - U * 2.0; tiles = []
for dy in (0, 35, -35):
    tiles.append(fc if dy == 0 else rv.label(Image.new("RGB", (640, 676), "white"), ""))
    tiles.append(rv.label(lkc.shot(pf, 17, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1c yaw{dy:+d}"))
    tiles.append(rv.label(lkd.shot(pf, 17, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1d yaw{dy:+d}"))
pc = o - U * 11.0
for dy in (0, -35):
    tiles.append(ac if dy == 0 else rv.label(Image.new("RGB", (640, 676), "white"), ""))
    tiles.append(rv.label(lkc.shot(pc, 10, FY + dy, -10, 640, mode="lit", Hh=676)[0], f"r1c chin yaw{dy:+d}"))
    tiles.append(rv.label(lkd.shot(pc, 10, FY + dy, -10, 640, mode="lit", Hh=676)[0], f"r1d chin yaw{dy:+d}"))
rv.grid(tiles, 3).convert("RGB").save(OUT / "r1d_face_vs_art.jpg", quality=90)
pb = o + U * 1.5; tiles = []
for dy in (60, 90, -60, -90):
    tiles.append(rv.label(lkc.shot(pb, 9, FY + dy, 0, 600, mode="lit")[0], f"r1c head yaw{dy:+d}"))
    tiles.append(rv.label(lkd.shot(pb, 9, FY + dy, 0, 600, mode="lit")[0], f"r1d head yaw{dy:+d}"))
rv.grid(tiles, 4).convert("RGB").save(OUT / "r1d_sides.jpg", quality=88)
# beads at 60 px/mm (600 px over 10 mm)
spots = [("necklaces centre", [0, -9, 47], 0, 5), ("necklace R green strand", [-7.6, -3.9, 51.9], -61, 33),
         ("necklace L shoulder", [10.0, 2.0, 63.7], -45, 23), ("R armlet", [-33, -4, 62], 60, 0), ("L armlet", [35, -2, 57], -60, 0),
         ("crown front", [-3, -8, 107], 0, 0), ("crown R side", [-19.4, -10.1, 106.6], 50, 10), ("anklet", [-16, -24, 15], 0, 15),
         ("back waist", [0, 22, 32], 180, 0)]
tiles = []
for nm, p, y, el in spots:
    tiles.append(rv.label(lkc.shot(np.array(p, float), 5.0, y, el, 600, mode="lit")[0], f"r1c {nm}"))
    tiles.append(rv.label(lkd.shot(np.array(p, float), 5.0, y, el, 600, mode="lit")[0], f"r1d {nm}"))
rv.grid(tiles, 4).convert("RGB").save(OUT / "r1d_beads.jpg", quality=88)
print("renders done", OUT)
