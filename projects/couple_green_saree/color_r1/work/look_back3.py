import sys, json; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
from PIL import ImageDraw
z = np.load("projects/couple_green_saree/color_r1/work/body.npz"); V = z["v"].astype(float); F = z["f"]; L = z["l"].astype(np.int16); P = z["person"]
r = np.load("projects/couple_green_saree/color_r1/work/bride_relief.npy")
keep = P == 1
rf = np.nanmean(r[F], 1)
th = 0.05
Lr = np.full(len(F), 6, np.int16); Lr[rf < -th] = 7; Lr[rf > th] = 8
Lr[np.isnan(rf)] = 6
c = V[F].mean(1)
lk = rv.Look(V, F[keep], L[keep]); lr = rv.Look(V, F[keep], Lr[keep])
p = tuple(float(a) for a in sys.argv[1].split(",")); half = float(sys.argv[2]); yaws = [float(a) for a in sys.argv[3].split(",")]
tiles = []
for y in yaws:
    im, cam = lk.shot(p, half, y, 0, 700, mode="grey")
    ids, _ = lk.ids(p, half, y, 0, 700)
    # grid every 5 mm in world x/z (projected world points on the surface) : draw tick labels of face centroid coords
    d = ImageDraw.Draw(im)
    for v in range(50, 700, 100):
        for u in range(50, 700, 100):
            fid = ids[v, u]
            if fid >= 0:
                q = c[np.flatnonzero(keep)[fid]]
                d.ellipse((u - 2, v - 2, u + 2, v + 2), fill=(255, 0, 0)); d.text((u + 3, v), f"{q[0]:.0f},{q[1]:.0f},{q[2]:.0f}", fill=(200, 0, 0))
    tiles.append(rv.label(im, f"grey y{y:.0f}"))
    tiles.append(rv.label(lr.shot(p, half, y, 0, 700, mode="flat")[0], f"relief y{y:.0f}"))
    tiles.append(rv.label(lk.shot(p, half, y, 0, 700, mode="lit")[0], f"lit y{y:.0f}"))
rv.grid(tiles, 3).save(sys.argv[4])
