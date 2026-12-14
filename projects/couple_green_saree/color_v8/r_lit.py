"""color_v8 LIT renders for the owner (owner 2026-12-14: "renders you sent are 2d"): filament colours WITH light and
shade, so the sculpt reads as 3D.  Joined hero (front, big), joined turnaround 0/30/-30/180, per person 4-side lit
turnaround, both faces lit at yaw 0/+-35/+-60/+-90/180.  usage: r_lit.py final.npz TAG"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8, rv
z = np.load(sys.argv[1]); TAG = sys.argv[2]
V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16); per = z["person"].astype(int)
lk = rv.Look(V, F, L)
lo, hi = V.min(0), V.max(0); cen = (lo + hi) / 2; half = float((hi[2] - lo[2]) / 2 * 1.03)
im, _ = lk.shot(cen, half, 0, 0, 1100, mode="lit", Hh=1500)
im.convert("RGB").save(H / f"renders/{TAG}_hero_front.jpg", quality=92)
rv.turnaround(lk, yaws=(0, 30, -30, 180), W=620, Hh=1000, mode="lit", centre=cen, half=half,
              title="lit ").convert("RGB").save(H / f"renders/{TAG}_joined_lit.jpg", quality=90)
for who, pid in (("groom", 0), ("bride", 1)):
    m = per == pid
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    lp = rv.Look(V[vs], rm[F[m]], L[m])
    Vp = V[vs]; l2, h2 = Vp.min(0), Vp.max(0)
    rv.turnaround(lp, W=520, Hh=1000, mode="lit", centre=(l2 + h2) / 2, half=float((h2[2] - l2[2]) / 2 * 1.04),
                  title=f"{who} lit ").convert("RGB").save(H / f"renders/{TAG}_turn_{who}_lit.jpg", quality=90)
hd = v8.heads()
for who in ("groom", "bride"):
    o = np.asarray(hd[who]["origin"]); U = np.asarray(hd[who]["up"])
    c = V[F].mean(1); m = (np.linalg.norm(c - o, axis=1) < 30) & (per == (0 if who == "groom" else 1))
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    lf = rv.Look(V[vs], rm[F[m]], L[m])
    tiles = []
    for yw in (0, -35, 35, -60, 60, -90, 90, 180):
        im, _ = lf.shot(o - U * 3.0, 12.5, yw + hd[who]["yaw_deg"], 0, 600, mode="lit")
        tiles.append(rv.label(im, f"{who} lit y{yw}"))
    rv.grid(tiles, 4).convert("RGB").save(H / f"renders/{TAG}_face_{who}_lit.jpg", quality=90)
print("ok")
