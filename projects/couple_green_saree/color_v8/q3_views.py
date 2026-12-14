"""q3: head view sheet with the WHOLE head selected (person ball R mm, so the back view really shows the back of the
head; the coordinator's y180 tile showed the face from behind: back of head outside the 14-33 mm selection).
Columns: clay grey | each npz lit.  Views 'yaw:elev,...'.  Optional FLAG=mask.npy (faces of the first npz) painted
green (label 4) in an extra column.  usage: q3_views.py OUT.jpg who u v half views a.npz [b.npz ...]"""
import sys, os
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8, rv
out, who, u, v, half = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6])
views = [tuple(float(x) for x in s.split(":")) for s in sys.argv[6].split(",")]; paths = sys.argv[7:]
hd = v8.heads()[who]; o = np.asarray(hd["origin"]); R = np.asarray(hd["right"]); U = np.asarray(hd["up"])
p = o + u * R + v * U + float(os.environ.get("Q3_N", 0)) * np.asarray(hd["normal"]); RAD = float(os.environ.get("Q3_RAD", 40))
W = int(os.environ.get("Q3_W", 520)); cols = []
for k, path in enumerate(paths):
    z = np.load(path); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
    c = V[F].mean(1); m = (np.linalg.norm(c - o, axis=1) < RAD) & (z["person"] == (0 if who == "groom" else 1))
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    cols.append((Path(path).stem, rv.Look(V[vs], rm[F[m]], L[m])))
    if k == 0 and os.environ.get("FLAG"):
        fl = np.load(os.environ["FLAG"]).astype(bool); L2 = L.copy(); L2[fl] = 4
        cols.append(("FLAG green", rv.Look(V[vs], rm[F[m]], L2[m])))
tiles = []
for yw, el in views:
    g, _ = cols[0][1].shot(p, half, yw + hd["yaw_deg"], el, W, mode="grey"); tiles.append(rv.label(g, f"clay y{yw:+.0f} e{el:+.0f}"))
    for nm, lk in cols:
        n, _ = lk.shot(p, half, yw + hd["yaw_deg"], el, W, mode="lit"); tiles.append(rv.label(n, f"{nm} y{yw:+.0f} e{el:+.0f}"))
rv.grid(tiles, 1 + len(cols)).convert("RGB").save(out, quality=88); print("ok", out)
