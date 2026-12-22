"""debug: her torso-layer faces chequered by chart theta (10 deg) and z (5 mm), other faces grey, at back/side yaws"""
import sys
sys.path.insert(0, "projects/couple_green_saree/color_r1"); sys.path.insert(0, "projects/couple_green_saree/color_r1/back")
import numpy as np, rv, chart, trace
from PIL import ImageDraw
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); P = z["person"]
sel = P == 1
ch = trace.roll(chart.chart(V, F, sel))
c = V[F].mean(1)
ax = np.array([18.0, -1.0])
th = np.degrees(np.arctan2(c[:, 1] - ax[1], c[:, 0] - ax[0])) % 360
rr = np.hypot(c[:, 0] - ax[0], c[:, 1] - ax[1])
i = np.clip(np.round((165 - c[:, 2]) / 0.12).astype(int), 0, ch["ids"].shape[0] - 1)
j = np.clip((th / 0.4).astype(int), 0, ch["ids"].shape[1] - 1)
rc = ch["r"][i, j]
layer = sel & (c[:, 2] > 100) & (c[:, 2] < 165) & np.isfinite(rc) & (rr < rc + 0.6)
Lg = np.full(len(F), 6, np.int16)
chk = ((th // 10).astype(int) + (c[:, 2] // 5).astype(int)) % 2
Lg[layer & (chk == 0)] = 7; Lg[layer & (chk == 1)] = 9
Lg[layer & ((th // 30).astype(int) % 2 == 0) & (chk == 1)] = 10
lk = rv.Look(V, F[sel], Lg[sel])
tiles = []
for y in [float(a) for a in sys.argv[3].split(",")]:
    im, cam = lk.shot((16, 4, 135), 34, y, 0, 600, mode="lit")
    d = ImageDraw.Draw(im)
    for t in range(0, 360, 30):
        tt = np.radians(t + 5)
        for zz in (120, 150):
            p = np.array([ax[0] + 16 * np.cos(tt), ax[1] + 16 * np.sin(tt), zz])
            q = cam.project(p[None])[0]
            if 0 < q[0] < 600 and 0 < q[1] < 600:
                d.text((q[0], q[1]), str(t), fill=(0, 0, 0))
    tiles.append(rv.label(im, f"y{y:.0f}"))
rv.grid(tiles, len(tiles)).save(sys.argv[2])
