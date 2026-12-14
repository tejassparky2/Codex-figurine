"""color_v8: one flat close-up per autocheck leak >= 0.5 mm2 (leaks.py log lines), camera along the mean normal
within 1 mm of the point.  usage: r_leakspots.py in.npz leaks.log OUT.jpg [half_mm]"""
import sys, re
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, rv, meshops
z = np.load(sys.argv[1]); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
half = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
c = V[F].mean(1).astype(float); nr, ar = meshops.face_normals_areas(V.astype(float), F)
lk = rv.Look(V, F, L); tiles = []
for i, line in enumerate(l for l in open(sys.argv[2]) if re.match(r"\s+(strand|island|contact)", l)):
    m = re.search(r"\[([-\d.]+), ([-\d.]+), ([-\d.]+)\]", line); p = np.array([float(m.group(k)) for k in (1, 2, 3)])
    s = np.linalg.norm(c - p, axis=1) < 1.0; nn = (nr[s] * ar[s, None]).sum(0); nn /= max(np.linalg.norm(nn), 1e-9)
    yaw = float(np.degrees(np.arctan2(nn[0], -nn[1]))); el = float(np.degrees(np.arcsin(np.clip(nn[2], -1, 1))))
    img, _ = lk.shot(p, half, yaw, el, 300, mode="flat")
    w = line.split()
    tiles.append(rv.label(img, f"{i} {w[0]} {w[1]} {w[2]}"))
rv.grid(tiles, 8).convert("RGB").save(sys.argv[3], quality=85); print(len(tiles))
