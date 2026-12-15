"""Bindi = FLAT red dot (PROVEN C8, memory bindi-always-flat-paint), place and size from the owner art: centre midway
between the two inner brow ends at their height (art: x 602 between 591 / 615, y 273 vs 274 / 276), diameter
0.084 x pupil distance (5 px of 59.5 px) -> DIAM mm.  Picked in the bride's face view (yaw 70, the q_face camera) at
pixel PX, then every face within DIAM/2 (geodesic ~ 3D on this smooth forehead) facing the camera -> red.
usage: e4_bindi.py IN.npz OUT.npz [px py] [DIAM]"""
import sys, math, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, rv
o = np.array([11.0, -15.0, 89.0]); YAW, HALF, WPX = 70.0, 7.0, 720
px = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (440, 90)
DIAM = float(sys.argv[5]) if len(sys.argv) > 5 else 1.1
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
c = V[F].mean(1); m = np.linalg.norm(c - o, axis=1) < 22; fidx = np.flatnonzero(m)
rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
lk = rv.Look(V[vs], rm[F[m]], L[m]); ids, cam = lk.ids(o, HALF, YAW, 0, WPX)
f0 = fidx[ids[px[1], px[0]]]; B = c[f0]
a = math.radians(YAW); d = np.array([math.sin(a), math.cos(a), 0.0])
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(n, axis=1); n /= np.maximum(2 * A, 1e-12)[:, None]
take = (np.linalg.norm(c - B, axis=1) < DIAM / 2) & (n @ d < -0.2) & (L == 0)
L[take] = 7
z["l"] = L.astype(np.asarray(z["l"]).dtype); z["protect"] = z.get("protect", np.zeros(len(F), bool)).astype(bool) | take
np.savez_compressed(sys.argv[2], **z)
info = {"centre": B.round(3).tolist(), "diam_mm": DIAM, "red_mm2": round(float(A[take].sum()), 3), "faces": int(take.sum())}
json.dump(info, open(sys.argv[2] + ".json", "w")); print(info)
