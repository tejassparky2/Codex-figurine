"""color_v8 helper: close-up of given faces (flat + grey) from their mean normal.  usage: r_spots.py in.npz OUT.jpg f1,f2,..."""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, rv, meshops, math
z = np.load(sys.argv[1]); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
fs = [int(x) for x in sys.argv[3].split(",")]
nrm, _ = meshops.face_normals_areas(V.astype(float), F)
lk = rv.Look(V, F, L); tiles = []
for f in fs:
    p = V[F[f]].mean(0); nv = nrm[f]
    yaw = math.degrees(math.atan2(-nv[0], -nv[1])) ; el = math.degrees(math.asin(max(-1, min(1, -nv[2])))) * 0.5
    for mode in ("flat", "grey"):
        im, _ = lk.shot(p, 6, yaw, el, 360, mode=mode); tiles.append(rv.label(im, f"face {f} {mode} y{yaw:.0f}"))
rv.grid(tiles, 4).convert("RGB").save(sys.argv[2], quality=88)
