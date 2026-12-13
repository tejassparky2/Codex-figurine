"""krishna r1c review renders: r1c_turnaround.jpg (front/right/back/left, one locked lens), r1c_face_vs_art.jpg (rows
yaw 0 / +35 / -35: art | r1b | r1c, + chin row: r1b | r1c lower), r1c_face.jpg (r1c at 8 views), r1c_jewellery.jpg."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
import rv
from PIL import Image
zb = np.load(r.B1 / "krishna_r1b.npz"); zc = np.load(r.WB / "krishna_r1c.npz")
lkb = rv.Look(zb["v"].astype(float), zb["f"].astype(np.int64), zb["l"].astype(np.int16))
V = zc["v"].astype(float); lkc = rv.Look(V, zc["f"].astype(np.int64), zc["l"].astype(np.int16))
o, U, FY = r.O, r.EV, r.h["yaw"]
art_t = Image.open(r.job.JOBD / "input/krishna_art.jpg").convert("RGB")
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.03
t = rv.turnaround(lkc, yaws=(0, 90, 180, 270), W=1000, Hh=1200, mode="lit", centre=ctr, half=half, title="r1c ")
t.convert("RGB").save(r.RD / "r1c_turnaround.jpg", quality=90)
fc = rv.label(art_t.crop((440, 180, 800, 560)).resize((640, 676)), "art (input, with tilak)")
pf = o - U * 2.0; tiles = []
for dy in (0, 35, -35):
    tiles.append(fc if dy == 0 else rv.label(Image.new("RGB", (640, 676), "white"), ""))
    tiles.append(rv.label(lkb.shot(pf, 17, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1b yaw{dy:+d}"))
    tiles.append(rv.label(lkc.shot(pf, 17, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1c yaw{dy:+d}"))
pc = o - U * 11.0
for dy in (0, -35):
    tiles.append(rv.label(Image.new("RGB", (640, 676), "white"), "chin"))
    tiles.append(rv.label(lkb.shot(pc, 10, FY + dy, -10, 640, mode="lit", Hh=676)[0], f"r1b chin yaw{dy:+d}"))
    tiles.append(rv.label(lkc.shot(pc, 10, FY + dy, -10, 640, mode="lit", Hh=676)[0], f"r1c chin yaw{dy:+d}"))
rv.grid(tiles, 3).convert("RGB").save(r.RD / "r1c_face_vs_art.jpg", quality=90)
tiles = []
for dy, el in ((0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0), (0, 35)):
    tiles.append(rv.label(lkc.shot(pf, 17, FY + dy, el, 520, mode="lit")[0], f"r1c yaw{dy:+d} el{el:+d}"))
rv.grid(tiles, 4).convert("RGB").save(r.RD / "r1c_face.jpg", quality=88)
spots = [("R armlet", [-33, -4, 62], 10, 60, 0), ("anklet", [-16, -24, 15], 10, 0, 15), ("back waist", [0, 22, 32], 18, 180, 0),
         ("back waist R", [-12, 18, 30], 10, 150, 0), ("crown front", [-3, -8, 107], 18, 0, 0), ("L armlet", [35, -2, 57], 10, -60, 0)]
tiles = [rv.label(lkc.shot(np.array(p, float), hh, y, el, 480, mode="lit")[0], nm) for nm, p, hh, y, el in spots]
rv.grid(tiles, 3).convert("RGB").save(r.RD / "r1c_jewellery.jpg", quality=88)
print("renders done")
