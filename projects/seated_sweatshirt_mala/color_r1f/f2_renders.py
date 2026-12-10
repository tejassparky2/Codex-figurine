"""color_r1f f2 renders (from color_r1e/e2_renders.py, reference = r1e): only the eye views.
  r1f_owner_view.png          grey | r1e | r1f, bust front (owner view, world yaw 0) and bust yaw +-20
  r1f_face_y<yaw>.png         grey | r1e | r1f face close-ups, face yaw 0 / +35 / -35 (50 px/mm)
  r1f_eyes.png                eye band grey | r1e | r1f at face yaw 0 / +35 / -35 and bust front (80 px/mm)
  r1f_eye_<side>.png          one eye, grey | r1e | r1f, face yaw 0 and bust front (200 px/mm)
usage: f2_renders.py"""
import sys
from pathlib import Path
HF = Path(__file__).resolve().parent
sys.path.insert(0, str(HF.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import rv  # noqa: E402
from PIL import Image  # noqa: E402

P = "r1f"; OUT = HF / "renders"; OUT.mkdir(exist_ok=True)
z = np.load(HF / "final_r1f.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
lk = rv.Look(V, F, L)
zb = np.load(HF.parent / "color_r1e/final_r1e.npz")
lkb = rv.Look(zb["v"].astype(float), zb["f"].astype(np.int64), zb["l"].astype(np.int16))
h = job.head(); o, U = h["origin"], h["up"]; FY = h["yaw"]
TRI = ((lk, "grey", "grey"), (lkb, "lit", "r1e"), (lk, "lit", P))

tiles = []
for yy in (0.0, 20.0, -20.0):
    for lk_, md, nm in TRI:
        tiles.append(rv.label(lk_.shot(o - U * 5.0, 19.0, yy, 0, 1000, mode=md, Hh=1250, ss=2)[0], f"{nm} owner view (bust yaw {yy:+.0f})"))
rv.grid(tiles, 3).save(OUT / f"{P}_owner_view.png")

for dy in (0, 35, -35):
    tri = Image.new("RGB", (4800, 1600), "white")
    for i_, (lk_, md, nm) in enumerate(TRI):
        tri.paste(rv.label(lk_.shot(o - U * 2.0, 16, FY + dy, 0, 1600, mode=md, ss=2)[0], f"{nm} face yaw{dy:+d} (50 px/mm)"), (1600 * i_, 0))
    tri.save(OUT / f"{P}_face_y{dy:+04d}.png")

tiles = []; pe = o + U * 0.3
for nm, yy in (("face yaw+0", FY), ("face yaw+35", FY + 35), ("face yaw-35", FY - 35), ("BUST FRONT (owner view)", 0.0)):
    for lk_, md, lab in TRI:
        tiles.append(rv.label(lk_.shot(pe, 11, yy, 0, 1800, mode=md, Hh=880, ss=2)[0].resize((900, 440)), f"{lab} {nm}"))
rv.grid(tiles, 3).save(OUT / f"{P}_eyes.png")

for side in ("eye_l", "eye_r"):
    pc = np.asarray(h[side]["iris"], float)
    tiles = []
    for nm, yy in (("face yaw+0", FY), ("bust front", 0.0)):
        for lk_, md, lab in TRI:
            tiles.append(rv.label(lk_.shot(pc, 4.5, yy, 0, 1800, mode=md, Hh=1000, ss=2)[0].resize((900, 500)), f"{lab} {side} {nm}"))
    rv.grid(tiles, 3).save(OUT / f"{P}_{side}.png")
print("wrote", OUT)
