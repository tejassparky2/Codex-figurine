"""Close-ups of every leak in a leaks.json (leaks.py output, WORKING frame): each leak seen face-on along the normal of
the nearest face, flat colour at half 2.5 mm with a ring on the spot, the same lit, and an 8 mm context view.
usage: leakview.py part_soled.npz leaks.json out.png [Z_OFFSET=1.0]   (welded/<p>.npz is the soled frame: +1 mm z)"""
import sys, json, math
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
from PIL import ImageDraw
from scipy.spatial import cKDTree

npz, lj, out = sys.argv[1:4]
dz = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
z = np.load(npz); V = z["v"].astype(float) + [0, 0, dz]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
A = np.linalg.norm(N, axis=1); N /= A[:, None] + 1e-12
tree = cKDTree(C)
lk = rv.Look(V, F, L)
rows = json.load(open(lj))
tiles = []
for i, r in enumerate(rows):
    p = np.asarray(r["working"], float)
    idx = tree.query_ball_point(p, 0.6)
    if not idx:
        idx = [tree.query(p)[1]]
    n = (N[idx] * A[idx, None]).sum(0); n /= np.linalg.norm(n) + 1e-12
    yaw = math.degrees(math.atan2(-n[0], -n[1])); el = math.degrees(math.asin(np.clip(n[2], -0.95, 0.95)))
    t = f"{i} {r['kind'][:3]} {r['frm']}>{r['to']} {r['mm2']} z{p[2]:.0f} y{yaw:.0f} e{el:.0f}"
    for half, mode in ((2.5, "flat"), (2.5, "lit"), (8, "flat")):
        im, _ = lk.shot(p, half, yaw, el, 260, mode=mode)
        d = ImageDraw.Draw(im); rr = 130 * (0.5 / half) * 1.6
        d.ellipse((130 - rr, 130 - rr, 130 + rr, 130 + rr), outline=(255, 0, 255), width=2)
        tiles.append(rv.label(im, t if half == 2.5 and mode == "flat" else f"{i} {mode} h{half}"))
rv.grid(tiles, 6).save(out)
print("wrote", out, len(rows), "leaks")
