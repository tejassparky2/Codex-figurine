"""color_v8 s4: grey clay / flat close-ups of his face with the glasses frame HIDDEN (s4frame faces removed), to see what
clay lies under / behind the frame (brows, eye corners).  usage: s4_noframe.py in.npz OUT.jpg u v half "yaw:elev,..." """
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8, rv
z = np.load(sys.argv[1]); out = sys.argv[2]; u, v, half = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
views = [tuple(float(x) for x in t.split(":")) for t in sys.argv[6].split(",")]
V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
hd = v8.heads()["groom"]; o = np.asarray(hd["origin"]); R = np.asarray(hd["right"]); U = np.asarray(hd["up"])
p = o + u * R + v * U
c = V[F].mean(1); m = (np.linalg.norm(c - p, axis=1) < 3.2 * half) & (z["person"] == 0) & ~z["s4frame"].astype(bool)
rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
lk = rv.Look(V[vs], rm[F[m]], L[m])
W = int(max(480, min(900, 2 * half * 60))); tiles = []
for mode in ("grey", "flat"):
    for yw, el in views:
        im, _ = lk.shot(p, half, yw + hd["yaw_deg"], el, W, mode=mode)
        tiles.append(rv.label(im, f"noframe {mode} y{yw:+.0f} e{el:+.0f}"))
rv.grid(tiles, len(views)).convert("RGB").save(out, quality=90); print("ok", out)
