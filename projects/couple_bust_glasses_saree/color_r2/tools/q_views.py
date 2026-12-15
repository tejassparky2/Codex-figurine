"""Grey clay row over lit filament row, whole model or a region.  usage: q_views.py IN.npz OUT.jpg CX CY CZ HALF yaw,yaw,.. [elev]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "color_r1" / "tools"))
import numpy as np, rv
z = np.load(sys.argv[1]); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"]
o = np.array([float(a) for a in sys.argv[3:6]]); half = float(sys.argv[6]); yaws = [float(a) for a in sys.argv[7].split(",")]
el = float(sys.argv[8]) if len(sys.argv) > 8 else 0.0
lk = rv.Look(V, F, L); tiles = []
for mode in ("grey", "lit"):
    for yw in yaws:
        im, _ = lk.shot(o, half, yw, el, 700, mode=mode); tiles.append(rv.label(im.convert("RGB"), f"{mode} yaw {yw:g} el {el:g}"))
rv.grid(tiles, len(yaws)).save(sys.argv[2], quality=88); print("wrote", sys.argv[2])
