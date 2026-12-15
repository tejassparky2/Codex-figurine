"""r3i circle sheets: before | after | clay (after mesh, grey) per circle at the face's front and +-30 deg, lit.
usage: i9_circles.py OUTDIR   (reads color_r3h/parts and color_r3i/parts)"""
import sys, json
from pathlib import Path
import numpy as np
J = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(J / "color_r1" / "tools"))
import rv  # noqa: E402
def look(p):
    z = np.load(p); l_ = z["l"].copy()
    if "brush_gold" in z.files: l_[z["brush_gold"].astype(bool)] = 6
    return rv.Look(z["v"].astype(np.float32), z["f"].astype(np.int64), l_), z["v"][z["f"].astype(np.int64)].mean(1)
fr = json.load(open(J / "color_r1/work/frames.json"))["bride"]; o, R, U = (np.array(fr[k]) for k in ("origin", "right", "up"))
def surf(C, x, z):                     # frontmost centroid at world (x, z), hero front
    m = (np.abs(C[:, 0] - x) < 0.3) & (np.abs(C[:, 2] - z) < 0.3); return (x, float(C[m, 1].min()), z)
out = Path(sys.argv[1])
for who, spots in (("bride", None), ("groom", None)):
    a, _ = look(J / f"color_r3h/parts/{who}.npz"); b, C = look(J / f"color_r3i/parts/{who}.npz")
    if who == "bride":
        f = lambda u, v: tuple(o + u * R + v * U)
        spots = [("1 right brow", f(-7, 3.8), 4.5, 72.2), ("2 right eye outer corner", f(-9.3, 1.0), 3.2, 72.2), ("3 hairline", f(10, 8), 5, 72.2),
                 ("4 left eye outer corner", f(7.5, 0.5), 3.5, 72.2), ("5 mouth corner", f(-3.5, -11), 3.2, 72.2), ("6 jaw / hair", f(-12, -17.5), 4.5, 72.2),
                 ("B7 chest saree edge", surf(C, 10, 52), 14, 0.0), ("B7 shoulder fold", surf(C, 35, 63), 11, 0.0)]
    else:
        spots = [("G1 temple (front)", (-29, -6, 102), 5, 0.0), ("G1 sideburn edge (side)", (-29, 0, 100), 6, 60.0),
                 ("G2 brow", surf(C, -9, 104.3), 5.5, 0.0), ("G3 moustache end / lip corner", surf(C, -22.5, 89), 3.5, 0.0)]
    tiles = []
    for nm, p, h, y0 in spots:
        for dy in (0, -30, 30):
            for k, tag, mode in ((a, "r3h", "lit"), (b, "r3i", "lit"), (b, "clay", "grey")):
                im, _ = k.shot(np.array(p, float), h, y0 + dy, 0, 380, mode=mode)
                tiles.append(rv.label(im.convert("RGB"), f"{tag} {nm} yaw {dy:+d}"))
    rv.grid(tiles, 9).save(out / f"r3i_{who}_circles.jpg", quality=90); print("wrote", who)
