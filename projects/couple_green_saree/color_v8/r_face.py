"""color_v8 face close-ups: both heads at yaw 0/+-35/+-60/+-90/180 (+ above/below), grey clay + flat filament colours,
>= 40 px/mm (W px over 2*HALF mm), turned to each head's own face yaw.  usage: r_face.py in.npz TAG [W] [who]  (person faces only, so the other head never clips the view)"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8, rv
z = np.load(sys.argv[1]); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
TAG = sys.argv[2]; W = int(sys.argv[3]) if len(sys.argv) > 3 else 1040
WHO = sys.argv[4].split(",") if len(sys.argv) > 4 else ["groom", "bride"]
HALF = 12.5
hd = v8.heads()
for who in WHO:
    o = np.asarray(hd[who]["origin"]); Nn = np.asarray(hd[who]["normal"]); U = np.asarray(hd[who]["up"])
    c = V[F].mean(1); m = (np.linalg.norm(c - o, axis=1) < 30) & (z["person"] == (0 if who == "groom" else 1))
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    lk = rv.Look(V[vs], rm[F[m]], L[m])
    p = o - U * 3.0
    yaw0 = hd[who]["yaw_deg"]
    for mode in ("flat", "grey"):
        tiles = []
        for (yw, el) in ((0, 0), (-35, 0), (35, 0), (-60, 0), (60, 0), (-90, 0), (90, 0), (180, 0), (0, 35), (0, -35)):
            im, _ = lk.shot(p, HALF, yw + yaw0, el, W, mode=mode)
            tiles.append(rv.label(im, f"{who} {mode} y{yw} e{el} {W / (2 * HALF):.0f}px/mm"))
        rv.grid(tiles, 5).save(H / f"renders/{TAG}_{who}_{mode}.png")
        sm = rv.grid([t.resize((W // 3, W // 3)) for t in tiles], 5); sm.save(H / f"renders/{TAG}_{who}_{mode}_small.jpg")
print("ok")
