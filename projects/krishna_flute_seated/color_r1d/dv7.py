"""r1d: close-ups at given points, camera along the local surface normal.  python dv7.py OUT HALF "x,y,z;..." M1 M2 .."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, rv
OUT, HALF = sys.argv[1], float(sys.argv[2]); pts = [np.array([float(v) for v in s.split(",")]) for s in sys.argv[3].split(";")]
ms = sys.argv[4:]
looks = []
for m in ms:
    z = np.load(m); looks.append((m.split("/")[-1], rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16)), z["v"].astype(float), z["f"].astype(np.int64)))
_, _, V, F = looks[0]; c = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
tiles = []
for p in pts:
    near = np.linalg.norm(c - p, axis=1) < 1.0; nn = n[near].sum(0); nn /= np.linalg.norm(nn) + 1e-9
    yaw = float(np.degrees(np.arctan2(-nn[0], -nn[1]))); el = float(np.degrees(np.arcsin(np.clip(nn[2], -1, 1))))
    for nm, lk, _, _ in looks:
        tiles.append(rv.label(lk.shot(p, HALF, yaw, float(np.clip(el, -70, 70)), 420, mode="lit")[0], f"{nm} {np.round(p, 1).tolist()}"))
rv.grid(tiles, len(ms) * 2).convert("RGB").save(OUT, quality=88); print("ok")
