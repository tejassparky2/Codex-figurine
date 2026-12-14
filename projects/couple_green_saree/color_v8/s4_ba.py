"""color_v8 s4 before/after LIT close-ups for the owner: stage 3 (top row) vs stage 4 (bottom row), lit filament colours,
plus the GREY clay of the same views (middle row) so the paint can be checked against the sculpt.
usage: s4_ba.py OUT.jpg who u v half "yaw:elev,..." before.npz after.npz [--noframe]"""
import sys, os
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8, rv
out, who, u, v, half = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
views = [tuple(float(x) for x in t.split(":")) for t in sys.argv[6].split(",")]
paths = sys.argv[7:9]; nof = "--noframe" in sys.argv
hd = v8.heads()[who]; o = np.asarray(hd["origin"]); R = np.asarray(hd["right"]); U = np.asarray(hd["up"])
p = o + u * R + v * U + float(os.environ.get("BA_N", "0")) * np.asarray(hd["normal"])   # 4d: depth offset (temples)
W = int(max(480, min(760, 2 * half * 45)))
rows = []
for k, path in enumerate(paths):
    z = np.load(path); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
    c = V[F].mean(1); m = (np.linalg.norm(c - p, axis=1) < max(14.0, 3 * half)) & (z["person"] == (0 if who == "groom" else 1))
    if nof and "s4frame" in z.files:
        m &= ~z["s4frame"].astype(bool)
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    lk = rv.Look(V[vs], rm[F[m]], L[m])
    modes = ["lit", "grey"] if k == 0 else ["lit"]
    for mode in modes:
        row = []
        for yw, el in views:
            im, _ = lk.shot(p, half, yw + hd["yaw_deg"], el, W, mode=mode)
            tag = (os.environ.get("BA_TAGS", "stage3,stage4").split(",")[k]) if mode == "lit" else "clay"
            row.append(rv.label(im, f"{tag} {mode} y{yw:+.0f} e{el:+.0f} {W / (2 * half):.0f}px/mm"))
        rows.append(row)
order = [rows[0], rows[2], rows[1]]          # stage 3 lit / stage 4 lit / clay
rv.grid([t for r in order for t in r], len(views)).convert("RGB").save(out, quality=90); print("ok", out)
