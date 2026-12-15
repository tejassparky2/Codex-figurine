"""krishna r1e review renders (lit, filament colours, plain light background):
 r1e_hero_front.png, r1e_face_vs_art.jpg (art | r1d | r1e at yaw 0 / +35 / -35, eye close-ups yaw 0 / +-35, chin yaw 0 /
 -35), r1e_strands.jpg (the owner's two strand circles, r1d | r1e at 60 px/mm, front and side).
 python s8e_renders.py MESH [OUTDIR]"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
from pathlib import Path
import numpy as np, r, rv
from PIL import Image
mesh = sys.argv[1]; OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "renders"); OUT.mkdir(exist_ok=True)
zc = np.load(r.HB.parent / "color_r1d/work/krishna_r1d.npz"); zd = np.load(mesh)
lkc = rv.Look(zc["v"].astype(float), zc["f"].astype(np.int64), zc["l"].astype(np.int16))
V = zd["v"].astype(float); lkd = rv.Look(V, zd["f"].astype(np.int64), zd["l"].astype(np.int16))
o, U, FY = r.O, r.EV, r.h["yaw"]
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.03
img, _ = lkd.shot(ctr, half, 0, 0, 1400, mode="lit", Hh=1600); img.convert("RGB").save(OUT / "r1e_hero_front.png")
art_t = Image.open(r.job.JOBD / "input/krishna_art.jpg").convert("RGB")
blank = lambda: rv.label(Image.new("RGB", (640, 676), "white"), "")  # noqa
fc = rv.label(art_t.crop((440, 180, 800, 560)).resize((640, 676)), "art (input, with tilak)")
ec = rv.label(art_t.crop((470, 236, 760, 370)).resize((640, 296)).crop((0, 0, 640, 296)).resize((640, 676)), "art eyes")
ac = rv.label(art_t.crop((540, 380, 740, 520)).resize((640, 448)).crop((0, 0, 640, 448)).resize((640, 676)), "art chin")
pf = o - U * 2.0; pe = o + U * 0.3; pc = o - U * 11.0; tiles = []
for dy in (0, 35, -35):
    tiles += [fc if dy == 0 else blank(), rv.label(lkc.shot(pf, 17, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1d yaw{dy:+d}"),
              rv.label(lkd.shot(pf, 17, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1e yaw{dy:+d}")]
for dy in (0, 35, -35):
    tiles += [ec if dy == 0 else blank(), rv.label(lkc.shot(pe, 10.5, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1d eyes yaw{dy:+d}"),
              rv.label(lkd.shot(pe, 10.5, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1e eyes yaw{dy:+d}")]
for dy in (0, -35):
    tiles += [ac if dy == 0 else blank(), rv.label(lkc.shot(pc, 10, FY + dy, -10, 640, mode="lit", Hh=676)[0], f"r1d chin yaw{dy:+d}"),
              rv.label(lkd.shot(pc, 10, FY + dy, -10, 640, mode="lit", Hh=676)[0], f"r1e chin yaw{dy:+d}")]
rv.grid(tiles, 3).convert("RGB").save(OUT / "r1e_face_vs_art.jpg", quality=90)
# strands at 60 px/mm (600 px over 10 mm): owner circle 1 = top of the green strand at his LEFT shoulder, circle 2 = the
# green strand on his RIGHT chest (bottom bead at the hand + top over the shoulder)
spots = [("L shoulder strand top (circle 1)", [9.8, 2.0, 66.0], 0, 0), ("L shoulder strand top yaw-40", [10.0, 2.0, 65.5], -40, 10),
         ("R chest strand bottom (circle 2)", [-5.5, -6.0, 46.5], 30, 10), ("R chest strand top (circle 2)", [-10.5, -1.0, 59.0], 40, 10),
         ("R chest strand top yaw+70", [-11.5, 1.0, 61.5], 70, 15)]
tiles = []
for nm, p, y, el in spots:
    tiles.append(rv.label(lkc.shot(np.array(p, float), 5.0, y, el, 600, mode="lit")[0], f"r1d {nm}"))
    tiles.append(rv.label(lkd.shot(np.array(p, float), 5.0, y, el, 600, mode="lit")[0], f"r1e {nm}"))
rv.grid(tiles, 4).convert("RGB").save(OUT / "r1e_strands.jpg", quality=88)
print("renders done", OUT)
