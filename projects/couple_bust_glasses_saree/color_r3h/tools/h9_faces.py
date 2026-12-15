"""Final face close-ups for the owner: each face from its own front + yaw +-30, lit, 900 px.
usage: h9_faces.py GROOM.npz BRIDE.npz OUTDIR"""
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
g, b, out = look(sys.argv[1]), look(sys.argv[2]), Path(sys.argv[3])
for k, name, cen, half, y0 in ((g, "groom", (-16.3, -10.0, 94.0), 15.0, 0.0), (b, "bride", (10.8, -16.4, 86.0), 14.0, 72.2)):
    tiles = []
    for dy in (0, -30, 30):
        im, _ = k.shot(np.array(cen), half, y0 + dy, 0, 900, mode="lit")
        tiles.append(rv.label(im.convert("RGB"), f"{name} face yaw {dy:+d}"))
        if dy == 0:
            im.convert("RGB").save(out / f"face_{name}_front.png")
    rv.grid(tiles, 3).save(out / f"face_{name}_yaws.jpg", quality=92)
print("wrote", out)
