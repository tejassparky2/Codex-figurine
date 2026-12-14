"""Seen change of the earrings: flat label renders of A and B around each earring in the 13 views, pixels that differ
-> mm2 per view (limit 0.1).  usage: ear_vis.py A.npz B.npz [out.jpg]"""
import sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[1]))
import rv
A = np.load(sys.argv[1]); B = np.load(sys.argv[2])
EARS = {"earR": [8.3, 7.5, 166.8], "earL": [26.0, 5.8, 166.8]}
VIEWS = [(y, 0) for y in (0, 35, -35, 60, -60, 90, -90, 180)] + [(0, -25), (90, -25), (-90, -25), (180, -25), (0, 25)]
half, W = 3.5, 420; px = 2 * half / W
def sub(z, c):
    keep = np.linalg.norm(z["v"][z["f"]].mean(1) - c, axis=1) < 14
    return rv.Look(z["v"], z["f"][keep], z["l"][keep])
tiles = []; worst = 0
for nm, c in EARS.items():
    la, lb = sub(A, c), sub(B, c)
    row = []
    for yw, el in VIEWS:
        ia = np.asarray(la.shot(c, half, yw, el, W, mode="flat", ss=1)[0].convert("RGB")).astype(int)
        ib = np.asarray(lb.shot(c, half, yw, el, W, mode="flat", ss=1)[0].convert("RGB")).astype(int)
        d = (np.abs(ia - ib).sum(2) > 30)
        mm2 = d.sum() * px * px; worst = max(worst, mm2); row.append("%d,%d:%.3f" % (yw, el, mm2))
        if len(sys.argv) > 3:
            from PIL import Image
            im = ib.copy().astype(np.uint8); im[d] = [255, 0, 255]
            tiles.append(rv.label(Image.fromarray(im), f"{nm} y{yw} e{el} {mm2:.3f}mm2"))
    print(nm, "seen change mm2 per view:", " ".join(row))
print("worst view %.3f mm2 (limit 0.1)" % worst)
if len(sys.argv) > 3:
    rv.grid(tiles, 13).save(sys.argv[3], quality=88)
