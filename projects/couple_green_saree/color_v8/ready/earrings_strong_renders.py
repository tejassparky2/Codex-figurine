"""Bride earrings before (ready/final/bride_cv1.npz) / after (ready/final/bride_es.npz, stems thickened by ear_stem.py),
lit filament colours, yaw 0 / -90 / +90 per earring -> color_v8/renders/earrings_strong.jpg
v2 (17:20): columns before / round (bride_es, rod r 0.8, rejected look) / deep (bride_ep, deepen_frame straight back)"""
import os, sys
from pathlib import Path
H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H))
import numpy as np, rv
def look(p, c):
    z = np.load(p); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
    m = np.linalg.norm(V[F].mean(1) - c, axis=1) < 25
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    return rv.Look(V[vs], rm[F[m]], L[m])
tiles = []
for nm, c in (("earR", [8.3, 6.9, 165.5]), ("earL", [26.1, 4.8, 165.3])):
    c = np.asarray(c)
    lb, la = look(str(H / "ready/final/bride_cv1.npz"), c), look(str(H / "ready/final/bride_es.npz"), c)
    ld = look(str(H / os.environ.get("DEEP", "ready/final/bride_ep.npz")), c)   # DEEP / OUT env: alternative sheets
    for yw in (0, -90, 90):
        for tag, lk in (("before", lb), ("round", la), ("deep", ld)):
            im, _ = lk.shot(c, 5.5, yw, 0, 520, mode="lit")
            tiles.append(rv.label(im, f"{nm} {tag} y{yw}"))
rv.grid(tiles, 3).convert("RGB").save(H / os.environ.get("OUT", "renders/earrings_strong.jpg"), quality=90)
print("ok")
