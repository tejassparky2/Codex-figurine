import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1"); sys.path.insert(0, "projects/couple_green_saree/color_r1/work")
import numpy as np, rv, time
from relief import relief
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16); P = z["person"]
keep = P == 1
c = V[F].mean(1)
m = keep & (c[:, 2] > 60) & (c[:, 2] < 172)
t0 = time.time()
it = int(sys.argv[3]) if len(sys.argv) > 3 else 40
r = relief(V, F, m, it)
print("relief", time.time() - t0)
np.save("projects/couple_green_saree/color_r1/work/bride_relief.npy", r)
rf = np.nanmean(r[F], 1)
th = float(sys.argv[4]) if len(sys.argv) > 4 else 0.12
Lr = np.full(len(F), 6, np.int16); Lr[rf < -th] = 7; Lr[rf > th] = 8; Lr[~m] = 6
lk = rv.Look(V, F[keep], Lr[keep])
tiles = []
p = (16, 6, 128); half = 50
for y in (90, 135, 180, 225, 270):
    tiles.append(rv.label(lk.shot(p, half, y, 0, 560, mode="grey")[0], f"grey y{y}"))
    tiles.append(rv.label(lk.shot(p, half, y, 0, 560, mode="flat")[0], f"relief y{y}"))
rv.grid(tiles, 4).save(sys.argv[2])
