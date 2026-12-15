"""r1h review renders (copy of color_r1g/f3_renders.py, r1g -> r1h, r1e -> r1g) (lit, filament colours, plain light background):
 r1h_face_vs_art.jpg : art | r1g | r1h, lower face at yaw 0 / +35 / -35 and chin yaw 0 / -35; then two rows art | r1h at
                       the SAME scale and angle (owner target art owner_beard_target_art.jpg: mouth 350 px = the model's
                       12.35 mm lip width -> 28.3 px/mm; art mouth centre (525, 895) = model mouth centre): moustache, chin
 r1h_hero_front.png
 python f3_renders.py MESH [OUTDIR]"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
from pathlib import Path
import numpy as np, r, rv
from PIL import Image
mesh = sys.argv[1]; OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "renders"); OUT.mkdir(exist_ok=True)
zc = np.load(r.HB.parent / "color_r1g/work/krishna_r1g.npz"); zd = np.load(mesh)
lkc = rv.Look(zc["v"].astype(float), zc["f"].astype(np.int64), zc["l"].astype(np.int16))
V = zd["v"].astype(float); lkd = rv.Look(V, zd["f"].astype(np.int64), zd["l"].astype(np.int16))
o, U, EU, FY = r.O, r.EV, r.EU, r.h["yaw"]
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.03
img, _ = lkd.shot(ctr, half, 0, 0, 1400, mode="lit", Hh=1600); img.convert("RGB").save(OUT / "r1h_hero_front.png")
art_t = Image.open(r.job.JOBD / "input/krishna_art.jpg").convert("RGB")
tgt = Image.open(r.HB.parent / "color_r1e/renders/owner_beard_target_art.jpg").convert("RGB")
blank = lambda: rv.label(Image.new("RGB", (640, 676), "white"), "")  # noqa
fc = rv.label(art_t.crop((470, 250, 790, 588)).resize((640, 676)), "art")
ac = rv.label(art_t.crop((540, 380, 740, 520)).resize((640, 448)).crop((0, 0, 640, 448)).resize((640, 676)), "art chin")
pf = o - U * 8.5; pc = o - U * 11.0; tiles = []
for dy in (0, 35, -35):
    tiles += [fc if dy == 0 else blank(), rv.label(lkc.shot(pf, 12.5, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1g yaw{dy:+d}"),
              rv.label(lkd.shot(pf, 12.5, FY + dy, 0, 640, mode="lit", Hh=676)[0], f"r1h yaw{dy:+d}")]
for dy in (0, -35):
    tiles += [ac if dy == 0 else blank(), rv.label(lkc.shot(pc, 10, FY + dy, -10, 640, mode="lit", Hh=676)[0], f"r1g chin yaw{dy:+d}"),
              rv.label(lkd.shot(pc, 10, FY + dy, -10, 640, mode="lit", Hh=676)[0], f"r1h chin yaw{dy:+d}")]
top = rv.grid(tiles, 3).convert("RGB")
# matched rows: art crop (px) -> model window (mm) at 28.3 px/mm around the mouth centre
PXMM, AC, MC = 28.3, (525.0, 895.0), (0.74, -11.59)
rows = []
for nm, (x0, y0, x1, y1) in (("moustache", (205, 735, 845, 975)), ("chin", (205, 940, 845, 1260))):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    a_, b_ = MC[0] + (cx - AC[0]) / PXMM, MC[1] - (cy - AC[1]) / PXMM
    hv = (y1 - y0) / 2 / PXMM; S = 960 / (x1 - x0); Wt, Ht = 960, int(round((y1 - y0) * S))
    p = o + EU * a_ + U * b_
    t_art = rv.label(tgt.crop((x0, y0, x1, y1)).resize((Wt, Ht)), f"art {nm} (owner target)")
    t_mod = rv.label(lkd.shot(p, hv, FY, 0, Wt, mode="lit", Hh=Ht)[0], f"r1h {nm} yaw0, same scale")
    row = Image.new("RGB", (2 * Wt + 8, Ht), "white"); row.paste(t_art.convert("RGB"), (0, 0)); row.paste(t_mod.convert("RGB"), (Wt + 8, 0))
    rows.append(row)
Wd = max(top.width, max(rw.width for rw in rows)); Hd = top.height + sum(rw.height + 8 for rw in rows)
sheet = Image.new("RGB", (Wd, Hd), "white"); sheet.paste(top, (0, 0)); y = top.height + 8
for rw in rows:
    sheet.paste(rw, (0, y)); y += rw.height + 8
sheet.save(OUT / "r1h_face_vs_art.jpg", quality=90)
print("renders done", OUT)
