"""r3c eyes against the approved semi-real references, one row per person x yaw (0, +35, -35):
  teal bust face design (printed, approved) | green-saree couple r1e face (approved) | bust r3b | bust r3c   (~60 px/mm)
usage: c2_vs_ref.py R3B_GROOM R3B_BRIDE R3C_GROOM R3C_BRIDE FRAMES OUT.jpg"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "color_r1" / "tools"))
import numpy as np, rv
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]
TEAL = ROOT / "projects/teal_shirt_bust/color/r2/face-design.png"
GS = ROOT / "projects/couple_green_saree/color_r1e/coord"
YAW = {"groom": 13.2, "bride": 72.2}
TH = 480


def look(p):
    z = np.load(p); l_ = z["l"].copy()
    if "brush_gold" in z.files:
        l_[z["brush_gold"].astype(bool)] = 6
    return rv.Look(z["v"].astype(np.float32), z["f"].astype(np.int64), l_)


def fit(im, h=TH):
    im = im.convert("RGB"); return im.resize((int(im.width * h / im.height), h))


g3b, b3b, g3c, b3c, frames, out = sys.argv[1:7]
fr = json.load(open(frames))
teal = Image.open(TEAL); w, h = teal.size
teal = fit(teal.crop((int(0.26 * w), int(0.27 * h), int(0.74 * w), int(0.44 * h))))
rows = []
for who, pb, pc in (("groom", g3b, g3c), ("bride", b3b, b3c)):
    kb, kc = look(pb), look(pc)
    e = (np.array(fr[who]["eye_l_3d"]) + np.array(fr[who]["eye_r_3d"])) / 2
    D = fr[who]["interocular_mm"]
    for k, dy in ((0, 0), (1, 35), (2, -35)):
        gs = fit(Image.open(GS / f"face_{who}_{k}_y{dy}_e0.png"))
        tiles = [rv.label(teal.copy(), "teal bust design (approved)"), rv.label(gs, f"green saree r1e {who} y{dy:+d}")]
        half = 4.0; Wd = int(round((D + 4.0) * 60))
        for tag, kk in (("bust r3b", kb), ("bust r3c", kc)):
            im, _ = kk.shot(e, half, YAW[who] + dy, 0, Wd, mode="lit", Hh=TH)
            tiles.append(rv.label(fit(im), f"{tag} {who} yaw {dy:+d} (60 px/mm)"))
        W = sum(t.width for t in tiles); row = Image.new("RGB", (W, TH), (255, 255, 255)); x = 0
        for t in tiles:
            row.paste(t, (x, 0)); x += t.width
        rows.append(row)
Wm = max(r.width for r in rows); sheet = Image.new("RGB", (Wm, TH * len(rows)), (255, 255, 255))
for i, r in enumerate(rows):
    sheet.paste(r, (0, i * TH))
sheet.save(out, quality=90); print("wrote", out, sheet.size)
