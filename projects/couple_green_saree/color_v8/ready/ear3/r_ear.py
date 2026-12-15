import sys; from pathlib import Path
H = Path(r"C:\Users\tejas\Documents\figurines\projects\couple_green_saree\color_v8"); sys.path.insert(0, str(H))
import numpy as np, rv
tiles = []
for tag, p in (("before", "ready/final/bride_face3.npz"), ("STRONG", "ready/final/bride_face3e.npz")):
    z = np.load(H / p); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
    for nm, c, yws in (("earR", [8.3, 6.9, 165.5], (0, -60, 180)), ("earL", [26.1, 4.8, 165.3], (0, 60, 180))):
        c = np.array(c); m = np.linalg.norm(V[F].mean(1) - c, axis=1) < 9
        rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
        lk = rv.Look(V[vs], rm[F[m]], L[m])
        for yw in yws:
            im, _ = lk.shot(c, 4.0, yw, 0, 420, mode="lit"); tiles.append(rv.label(im, f"{tag} {nm} y{yw}"))
rv.grid(tiles, 6).convert("RGB").save(H / "renders/ear_strong_compare.jpg", quality=92); print("ok")
