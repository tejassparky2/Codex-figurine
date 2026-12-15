import sys; from pathlib import Path
H = Path(r"C:\Users\tejas\Documents\figurines\projects\couple_green_saree\color_v8"); sys.path.insert(0, str(H))
import numpy as np, v8, rv
hd = v8.heads()["bride"]; o = np.asarray(hd["origin"]); U = np.asarray(hd["up"])
rows = []
for tag, p in (("CLEAN-READY (now)", "ready/final/bride_clean.npz"), ("NEW face3", "ready/final/bride_face3.npz")):
    z = np.load(H / p); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
    c = V[F].mean(1); m = np.linalg.norm(c - o, axis=1) < 30
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    lf = rv.Look(V[vs], rm[F[m]], L[m])
    for yw in (0, -35, 35):
        im, _ = lf.shot(o + U * 1.5, 9.0, yw + hd["yaw_deg"], 5, 700, mode="lit"); rows.append(rv.label(im, f"{tag} y{yw}"))
rv.grid(rows, 3).convert("RGB").save(H / "renders/face3_compare.jpg", quality=92)
print("ok")
