"""Groom head close-ups BEFORE (ready/final/groom_up.npz) / AFTER (ready/glasses/g_strong.npz, the STRONG READY), lit filament colours:
art front (yaw 0), his face-on, face-on +-35, from below 25.  -> color_v8/renders/glasses_strong_*.jpg
usage: glasses_strong_renders.py [BEFORE.npz AFTER.npz [D.npz]]   (with D: a third column -> glasses_strong_sheet_D.jpg)"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(H))
import numpy as np, v8, rv
A = sys.argv[1] if len(sys.argv) > 2 else str(H / "ready/final/groom_up.npz")
B = sys.argv[2] if len(sys.argv) > 2 else str(H / "ready/glasses/g_strong.npz")
hd = v8.heads()["groom"]
o = np.asarray(hd["origin"], float) + np.array([0, 0, -1.0]); U = np.asarray(hd["up"], float); yd = float(hd["yaw_deg"])
def look(p):
    z = np.load(p); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
    c = V[F].mean(1); m = np.linalg.norm(c - o, axis=1) < 28
    rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    return rv.Look(V[vs], rm[F[m]], L[m])
la, lb = look(A), look(B)
D = sys.argv[3] if len(sys.argv) > 3 else None
ld = look(D) if D else None
views = (("art_front", 0.0, 0), ("face_on", yd, 0), ("face_m35", yd - 35, 0), ("face_p35", yd + 35, 0), ("below25", yd, -25))
tiles = []
for nm, yw, el in views:
    for tag, lk in (("before", la), ("A2" if D else "after", lb)) + ((("D", ld),) if D else ()):
        im, _ = lk.shot(o - U * 1.0, 10.5, yw, el, 640, mode="lit")
        tiles.append(rv.label(im, f"{tag} {nm}"))
        if not D or tag == "D":
            im.convert("RGB").save(H / f"renders/glasses_strong_{nm}_{tag}.jpg", quality=92)
rv.grid(tiles, 3 if D else 4).convert("RGB").save(H / ("renders/glasses_strong_sheet_D.jpg" if D else "renders/glasses_strong_sheet.jpg"), quality=90)
print("ok yaw_deg", yd)
