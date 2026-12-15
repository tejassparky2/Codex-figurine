"""r3j bride sheets: art | r3i | r3j | clay for the neckline, r3i | r3j | clay for the hairline (circle 3) and the jaw / hair (circle 6).
usage: j9_sheets.py ART.png R3I_bride.npz R3J_bride.npz OUTDIR GROOM.npz"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
J = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(J / "color_r1" / "tools"))
import rv  # noqa: E402
def look(p):
    z = np.load(p); l_ = z["l"].copy()
    if "brush_gold" in z.files: l_[z["brush_gold"].astype(bool)] = 6
    return rv.Look(z["v"].astype(np.float32), z["f"].astype(np.int64), l_)
art = Image.open(sys.argv[1]).convert("RGB"); a, b = look(sys.argv[2]), look(sys.argv[3]); out = Path(sys.argv[4]); s = art.width / 4096
def tile(k, tag, m, c, h, y, e, px): return rv.label(k.shot(np.array(c, float), h, y, e, px, mode=m)[0].convert("RGB"), f"{tag} yaw {y:+d} el {e:+d}")
def crop(bx, px, tag): return rv.label(art.crop([int(v * s) for v in bx]).resize((px, px), Image.LANCZOS), tag)
t = []
for e in (0, 25):
    for y in (-30, 0, 30, 60):
        t.append(crop((1500, 1500, 3300, 3300), 480, "art (front)"))
        t += [tile(k, n, m, (12, -18, 58), 24, y, e, 480) for k, n, m in ((a, "r3i", "lit"), (b, "r3j", "lit"), (b, "clay", "grey"))]
rv.grid(t, 8).save(out / "r3j_neck.jpg", quality=90)
t = []
for y in (0, 30, 45, 72):
    t += [crop((2250, 480, 3050, 1280), 480, "art (front)")] + [tile(k, n, m, (16, -22, 99), 8, y, 0, 480) for k, n, m in ((a, "r3i", "lit"), (b, "r3j", "lit"), (b, "clay", "grey"))]
rv.grid(t, 8).save(out / "r3j_hairline.jpg", quality=90)
t = []
for c, h in (((29.5, 3.2, 75), 6), ((26, 0, 71), 6)):
    for y, e in ((57, 0), (72, 0), (102, 0), (72, 20)) if h == 6 and c[2] == 75 else ((30, 0), (40, -10), (60, 0), (30, 20)):
        t += [tile(k, n, m, c, h, y, e, 480) for k, n, m in ((a, "r3i", "lit"), (b, "r3j", "lit"), (b, "clay", "grey"))]
rv.grid(t, 6).save(out / "r3j_jaw_hair.jpg", quality=90)
# the assembled couple: the neckline from the owner's angles, and the fold between her hand and his kurta
def both(br):
    g, z = np.load(sys.argv[5]), np.load(br); l_ = z["l"].copy(); l_[z["brush_gold"].astype(bool)] = 6
    return rv.Look(np.vstack([g["v"], z["v"]]).astype(np.float32), np.vstack([g["f"].astype(np.int64), z["f"].astype(np.int64) + len(g["v"])]), np.concatenate([g["l"], l_]))
ca, cb = both(sys.argv[2]), both(sys.argv[3]); t = []
for c, h, ve in (((4, -18, 54), 26, ((-30, 0), (0, 0), (30, 0), (60, 0), (-30, 25), (0, 25), (30, 25), (60, 25))), ((0, 0, 36), 8, ((30, 0), (30, 15)))):
    for y, e in ve: t += [tile(k, n, "lit", c, h, y, e, 480) for k, n in ((ca, "r3i couple"), (cb, "r3j couple"))]
rv.grid(t, 8).save(out / "r3j_couple_neck.jpg", quality=90); print("wrote", out)
