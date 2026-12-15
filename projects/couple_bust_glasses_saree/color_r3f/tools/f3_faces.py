"""r3f faces sheet: the bride alone, the r3e_faces bottom-row views (centre (10.8,-16.4,89.0), half 6.5, her face yaw 72.2
+ 0/-35/+35/-60/+60, 700 px, lit): top row BEFORE, bottom row AFTER.  usage: f3_faces.py BEFORE.npz AFTER.npz OUT.jpg TAGB TAGA"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "color_r1" / "tools"))
import rv  # noqa: E402
def look(p):
    z = np.load(p); l_ = z["l"].copy()
    if "brush_gold" in z.files:
        l_[z["brush_gold"].astype(bool)] = 6
    return rv.Look(z["v"].astype(np.float32), z["f"].astype(np.int64), l_)
tiles = []
for p, tag in ((sys.argv[1], sys.argv[4]), (sys.argv[2], sys.argv[5])):
    k = look(p)
    for dy in (0, -35, 35, -60, 60):
        im, _ = k.shot(np.array((10.8, -16.4, 89.0)), 6.5, 72.2 + dy, 0, 700, mode="lit")
        tiles.append(rv.label(im.convert("RGB"), f"{tag} bride yaw {dy:+d}"))
rv.grid(tiles, 5).save(sys.argv[3], quality=90); print("wrote", sys.argv[3])
