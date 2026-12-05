"""F1 side-by-side sheet: art | arm hero front | ...  then both faces at yaw 0 and +-35 for every arm.
Same renderer for every arm (color/r5/rt.py, imported read-only), PART frame (130 mm).
usage: sidebyside.py out.jpg name=parts_dir [name=parts_dir ...] [--px 700]"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

J = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(J / "color" / "r5"))
import rt  # noqa: E402

FACES = [("bride face", -5.8, 92.0, 10.0), ("groom face", 26.0, 101.0, 10.0)]
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("arms", nargs="+")
ap.add_argument("--px", type=int, default=700)
a = ap.parse_args()
P = a.px
art = cv2.imread(str(J / "approved" / "couple_v2.png"))
art = cv2.resize(art, (int(art.shape[1] * P / art.shape[0]), P))
heroes, faces = [rt.label(art, "art (approved)")], []
for spec in a.arms:
    name, d = spec.split("=", 1)
    Vs, Fs, Ls, off = [], [], [], 0
    for w in ("bride", "groom"):
        z = np.load(Path(d) / f"{w}.npz")
        Vs.append(np.asarray(z["v"], float)); Fs.append(np.asarray(z["f"]) + off); Ls.append(np.asarray(z["l"])); off += len(z["v"])
    V = np.concatenate(Vs); nf = sum(len(f) for f in Fs)
    sc = rt.Scene(V=V, F=np.concatenate(Fs), L=np.concatenate(Ls))
    lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2
    heroes.append(rt.label(sc.shot([c[0], c[1], c[2]], (hi[2] - lo[2]) * 0.53, 0, 0, P, True)[0], f"{name} ({nf:,} faces)"))
    for fname, x, zc, half in FACES:
        col = (np.abs(V[:, 0] - x) < half * 0.5) & (np.abs(V[:, 2] - zc) < half * 0.5)
        y = float(np.median(V[col, 1])) if col.any() else 0.0
        for yaw in (0, 35, -35):
            faces.append(rt.label(sc.shot([x, y, zc], half, yaw, 0, P // 2, True)[0], f"{name} {fname} {yaw}"))
    del sc
top = np.concatenate(heroes, 1)
rows = [faces[i:i + 6] for i in range(0, len(faces), 6)]
bot = np.concatenate([np.concatenate(r, 1) for r in rows], 0)
W = max(top.shape[1], bot.shape[1])
pad = lambda im: np.concatenate([im, np.full((im.shape[0], W - im.shape[1], 3), 255, np.uint8)], 1) if im.shape[1] < W else im
cv2.imwrite(a.out, np.concatenate([pad(top), pad(bot)], 0), [cv2.IMWRITE_JPEG_QUALITY, 88])
print("wrote", a.out)
