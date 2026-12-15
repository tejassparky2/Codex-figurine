"""Face close-ups, grey clay over lit colour, per head.  usage: q_face.py IN.npz OUT.jpg [who] [half] [yaws]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, rv
z = np.load(sys.argv[1]); V = z["v"].astype(np.float32); F = z["f"]; L = z["l"]
HEADS = {"groom": ((-16.4, -9.9, 97.0), 13.6), "bride": ((11.0, -15.0, 89.0), 70.0)}
who = sys.argv[3].split(",") if len(sys.argv) > 3 else list(HEADS)
half = float(sys.argv[4]) if len(sys.argv) > 4 else 9.0
yaws = [float(y) for y in sys.argv[5].split(",")] if len(sys.argv) > 5 else [0, -35, 35]
c = V[F].mean(1)
tiles = []
for w in who:
    o, yw = HEADS[w]; o = np.array(o)
    m = np.linalg.norm(c - o, axis=1) < 22
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    lk = rv.Look(V[vs], rm[F[m]], L[m])
    for mode in ("grey", "lit"):
        for d in yaws:
            im, _ = lk.shot(o, half, yw + d, 0, 720, mode=mode); tiles.append(rv.label(im, f"{w} {mode} y{d:+.0f}"))
rv.grid(tiles, len(yaws)).save(sys.argv[2], quality=88); print("wrote", sys.argv[2])
