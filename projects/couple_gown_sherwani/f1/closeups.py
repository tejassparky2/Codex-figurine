"""F1 close-ups (RULES 4.8c): both heads and the hands at yaw 0, +-35, +-60, +-90, 180, lit, one sheet per parts dir.
Renderer = the couple's color/r5/rt.py (imported read-only).  Points are in the 130 mm PART frame.
usage: closeups.py parts_dir out.jpg [--rows heads|hands|all] [--px 360]"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

J = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(J / "color" / "r5"))
import rt  # noqa: E402

# name, part-frame (x, z), half-size mm  (whole 150 frame -> part: x * 130/150, (z - 1) * 130/150)
TARGETS = {"heads": [("bride head", -5.8, 92.5, 15.0), ("groom head", 26.0, 102.0, 15.0)],
           "hands": [("clasped hands", 12.0, 66.0, 8.0), ("groom L hand+watch", 40.0, 48.5, 7.0),
                     ("bride R hand", -12.5, 50.0, 7.0)]}
YAWS = [0, 35, -35, 60, -60, 90, -90, 180]

ap = argparse.ArgumentParser(); ap.add_argument("parts"); ap.add_argument("out")
ap.add_argument("--rows", default="all"); ap.add_argument("--px", type=int, default=360)
a = ap.parse_args()
Vs, Fs, Ls, off = [], [], [], 0
for w in ("bride", "groom"):
    z = np.load(Path(a.parts) / f"{w}.npz")
    Vs.append(np.asarray(z["v"], float)); Fs.append(np.asarray(z["f"]) + off); Ls.append(np.asarray(z["l"])); off += len(z["v"])
V = np.concatenate(Vs)
sc = rt.Scene(V=V, F=np.concatenate(Fs), L=np.concatenate(Ls))
rows = TARGETS["heads"] + TARGETS["hands"] if a.rows == "all" else TARGETS[a.rows]
tiles = []
for name, x, zc, half in rows:
    col = (np.abs(V[:, 0] - x) < half * 0.5) & (np.abs(V[:, 2] - zc) < half * 0.5)
    y = float(np.median(V[col, 1])) if col.any() else 0.0
    for yaw in YAWS:
        img = sc.shot([x, y, zc], half, yaw, 0, a.px, True)[0]
        tiles.append(rt.label(img, f"{name} yaw {yaw}"))
cv2.imwrite(a.out, rt.grid(tiles, len(YAWS)), [cv2.IMWRITE_JPEG_QUALITY, 90])
print("wrote", a.out, len(tiles), "tiles")
