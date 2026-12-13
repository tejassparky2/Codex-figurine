"""krishna r1b review renders (renders only): r1b_turnaround.jpg (front/right/back/left, one locked lens),
r1b_face_vs_art.jpg (rows yaw 0 / +35 / -35: art | clay | r1 | r1b), r1b_face.jpg (r1b at 10 views).
usage: s8b_renders.py"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
import rv
from PIL import Image
z1 = np.load(r.R1 / "work/krishna_r1.npz"); zb = np.load(r.WB / "krishna_r1b.npz")
lk1 = rv.Look(z1["v"].astype(float), z1["f"].astype(np.int64), z1["l"].astype(np.int16))
V = zb["v"].astype(float); lkb = rv.Look(V, zb["f"].astype(np.int64), zb["l"].astype(np.int16))
o, U, FY = r.O, r.EV, r.h["yaw"]
art_t = Image.open(r.job.JOBD / "input/krishna_art.jpg").convert("RGB")
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.03
t = rv.turnaround(lkb, yaws=(0, 90, 180, 270), W=1000, Hh=1200, mode="lit", centre=ctr, half=half, title="r1b ")
t.convert("RGB").save(r.RD / "r1b_turnaround.jpg", quality=90)
fc = rv.label(art_t.crop((440, 180, 800, 560)).resize((640, 676)), "art (input, with tilak)")
pf = o - U * 2.0; tiles = []
for dy in (0, 35, -35):
    tiles.append(fc if dy == 0 else rv.label(Image.new("RGB", (640, 676), "white"), ""))
    tiles.append(rv.label(lkb.shot(pf, 17, FY + dy, 0, 640, mode="grey", Hh=676)[0], f"clay yaw{dy:+d}"))
    tiles.append(rv.label(lk1.shot(pf, 17, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1 yaw{dy:+d}"))
    tiles.append(rv.label(lkb.shot(pf, 17, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1b yaw{dy:+d}"))
rv.grid(tiles, 4).convert("RGB").save(r.RD / "r1b_face_vs_art.jpg", quality=90)
tiles = []
for dy, el in ((0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0), (0, 35)):
    tiles.append(rv.label(lkb.shot(pf, 17, FY + dy, el, 520, mode="lit")[0], f"r1b yaw{dy:+d} el{el:+d}"))
rv.grid(tiles, 4).convert("RGB").save(r.RD / "r1b_face.jpg", quality=88)
print("renders done")
