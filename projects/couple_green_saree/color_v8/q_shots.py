"""PORT q-round: square before/after shots (no art, no crop): rows = yaws, columns = v8 clay | each npz lit.
usage: q_shots.py OUT.jpg who u v half yaw,... a.npz [b.npz ...]"""
import sys, os
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8, rv
out, who, u, v, half = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6])
yaws = [float(y) for y in sys.argv[6].split(",")]; paths = sys.argv[7:]
hd = v8.heads()[who]; o = np.asarray(hd["origin"]); R = np.asarray(hd["right"]); U = np.asarray(hd["up"])
p = o + u * R + v * U
W = 585; looks = []
for path in paths:
    z = np.load(path); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
    c = V[F].mean(1); m = (np.linalg.norm(c - p, axis=1) < max(14.0, 3 * half)) & (z["person"] == (0 if who == "groom" else 1))
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    looks.append(rv.Look(V[vs], rm[F[m]], L[m]))
tiles = []
for y in yaws:
    g, _ = looks[0].shot(p, half, y + hd["yaw_deg"], 0, W, mode="grey"); tiles.append(rv.label(g, f"clay y{y:+.0f}"))
    for k, lk in enumerate(looks):
        n, _ = lk.shot(p, half, y + hd["yaw_deg"], 0, W, mode="lit"); tiles.append(rv.label(n, f"{Path(paths[k]).stem} y{y:+.0f}"))
rv.grid(tiles, 1 + len(looks)).convert("RGB").save(out, quality=88); print("ok", out)
