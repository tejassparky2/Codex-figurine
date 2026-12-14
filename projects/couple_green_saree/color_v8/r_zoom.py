"""color_v8 zoom sheet: one spot of a head (head-frame u right, v up, mm from the eye midpoint) in flat + grey at the
head's own yaw + YAWS, for one or more models side by side (rows = models).  usage:
  r_zoom.py OUT.jpg who u v half "0,-35,35" a.npz [b.npz ...]"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8, rv

out, who, u, v, half, yaws = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), \
    [float(a) for a in sys.argv[6].split(",")]
hd = v8.heads()[who]
o = np.asarray(hd["origin"]); R = np.asarray(hd["right"]); U = np.asarray(hd["up"])
p = o + u * R + v * U
W = int(max(480, min(900, 2 * half * 60)))
tiles = []
for path in sys.argv[7:]:
    z = np.load(path); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
    c = V[F].mean(1); m = np.linalg.norm(c - p, axis=1) < max(14.0, 3 * half)
    if "person" in z.files:
        m &= z["person"] == (0 if who == "groom" else 1)
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    lk = rv.Look(V[vs], rm[F[m]], L[m])
    for yw in yaws:
        for mode in ("flat", "edges"):
            if mode == "flat":
                im, _ = lk.shot(p, half, yw + hd["yaw_deg"], 0, W, mode="flat")
            else:   # grey clay with the colour boundaries drawn on it (paint vs sculpt in one picture)
                im, _ = lk.shot(p, half, yw + hd["yaw_deg"], 0, W, mode="grey")
                ids, _ = lk.ids(p, half, yw + hd["yaw_deg"], 0, W)
                ids = np.asarray(ids).astype(np.int64); ok = ids >= 0
                lab = np.where(ok, lk.L[np.clip(ids, 0, len(lk.L) - 1)], -1)
                e = np.zeros(lab.shape, bool)
                e[:, 1:] |= (lab[:, 1:] != lab[:, :-1]) & ok[:, 1:] & ok[:, :-1]
                e[1:, :] |= (lab[1:, :] != lab[:-1, :]) & ok[1:, :] & ok[:-1, :]
                a = np.asarray(im.convert("RGB").resize(lab.shape[::-1])).copy(); a[e] = (255, 0, 200)
                im = rv.Image.fromarray(a)
            tiles.append(rv.label(im, f"{Path(path).stem} {mode} y{yw:+.0f} {W / (2 * half):.0f}px/mm"))
rv.grid(tiles, 2 * len(yaws)).convert("RGB").save(out, quality=90)
print("ok", out)
