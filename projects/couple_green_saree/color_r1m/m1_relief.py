"""T0 / C6: groom chest relief (height above a Laplacian-smoothed copy of the white+gold+green chest) -> look at what is
bead geometry.  -> work/groom_relief.npy (per vertex, nan off the zone), renders/m1_relief_<tag>.jpg"""
import sys, time
import numpy as np
import m_common as mc
from m_common import rv, RL
t0 = time.time()
z, m = mc.load_li("groom")
V, F, L = z["V"], z["f"], z["l"]
C = V[F].mean(1)
zone = (C[:, 2] > 112) & (C[:, 2] < 178) & np.isin(L, [mc.WHITE, mc.GOLD, mc.GREEN]) & ~m["frame"]
ITERS = int(sys.argv[1]) if len(sys.argv) > 1 else 150
r = RL.relief(V, F, zone, iters=ITERS, lam=0.5)
np.save(mc.WORK / f"groom_relief{ITERS}.npy", r)
print("relief", ITERS, f"{time.time()-t0:.0f}s", np.nanpercentile(r, [5, 25, 50, 75, 95]).round(3))
rf = np.nanmean(r[F], 1)
lk = rv.Look(V, F, L, mc.HEX)
tiles = []
for y in (-16, -50, 20):
    im, _ = lk.shot((-5, -5, 158), 16, y, 0, 600, mode="grey"); tiles.append(rv.label(im, f"grey y{y}"))
    im, _ = lk.shot((-5, -5, 158), 16, y, 0, 600, mode="flat"); tiles.append(rv.label(im, f"li y{y}"))
    for t in (0.12, 0.25):
        Lt = L.copy(); zz = zone & np.isin(L, [mc.WHITE, mc.GOLD])
        Lt[zz & (rf > t)] = mc.GOLD; Lt[zz & ~(rf > t)] = mc.WHITE
        lk.set_labels(Lt)
        im, _ = lk.shot((-5, -5, 158), 16, y, 0, 600, mode="flat"); tiles.append(rv.label(im, f"relief>{t} y{y}"))
        lk.set_labels(L)
rv.grid(tiles, 4).save(mc.REN / f"m1_relief_{ITERS}.jpg", quality=85)
print("done", f"{time.time()-t0:.0f}s")
