"""Her nose on the grey sculpt, face-on in her head frame, with a head-frame (u right, v up) grid every 0.5 mm, plus
the same at yaw +-35 / below, to place the nath.  usage: nose_grid.py out.png [nath_beads.json]"""
import sys, json
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv, job
from PIL import ImageDraw

V, F, _ = job.base()
B = job.heads()["bride"]
o, R, U, N = (np.asarray(B[k], float) for k in ("origin", "right", "up", "normal"))
L = np.full(len(F), 6, np.int16)
beads = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else None
if beads:
    c = V[F].mean(1)
    for b in beads["centres"]:
        L[np.linalg.norm(c - np.asarray(b), axis=1) < beads["r"]] = 3
lk = rv.Look(V, F, L)
p = o + U * -3.2 + R * 1.2
tiles = []
for yaw, elev in ((B["yaw"] * -1 if False else 12.7, 0), (12.7 - 35, 0), (12.7 + 35, 0), (12.7, -35)):
    im, cam = lk.shot(p, 3.6, yaw, elev, 640, mode="lit")
    d = ImageDraw.Draw(im)
    if elev == 0 and yaw == 12.7:
        for k in np.arange(-3, 6.01, 0.5):
            for a, b in (((k, -7), (k, 1)), ((-3, k - 5), (6, k - 5))):
                pts = [o + R * a[0] + U * a[1] + N * 6, o + R * b[0] + U * b[1] + N * 6]
                q = cam.project(np.array(pts))
                w = 2 if abs(k - round(k)) < 1e-6 else 1
                d.line((q[0][0], q[0][1], q[1][0], q[1][1]), fill=(0, 120, 255) if w == 2 else (150, 200, 255), width=1)
        for u in range(-3, 7):
            q = cam.project(np.array([o + R * u + U * -6.8 + N * 6]))[0]
            d.text((q[0] + 2, q[1]), f"u{u}", fill=(0, 0, 200))
        for v in range(-7, 2):
            q = cam.project(np.array([o + R * -2.9 + U * v + N * 6]))[0]
            d.text((q[0] + 2, q[1] - 10), f"v{v}", fill=(0, 0, 200))
    tiles.append(rv.label(im, f"yaw {yaw:.1f} elev {elev}"))
rv.grid(tiles, 2).save(sys.argv[1])
