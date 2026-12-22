import sys, numpy as np, cv2
sys.path.insert(0, '..')
import r6, hmap
from scipy import ndimage as ndi
part, cx, cy, cz = sys.argv[1], *map(float, sys.argv[2:5]); out = sys.argv[5]
d = r6.load(r6.IN / f"{part}.npz"); V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1); N, ar = r6.normals(V, F)
c = np.array([cx, cy, cz]); near = r6.ball(V, F, c, 4.0, cen) & (L == 1) & (N[:, 1] < -0.2)
n = -(N[near] * ar[near, None]).sum(0); n = -n / np.linalg.norm(n)
n = (N[near] * ar[near, None]).sum(0); n /= np.linalg.norm(n)
print("normal", n.round(3))
sel = r6.ball(V, F, c, 12.0, cen)
pr = hmap.Proj(V, F, c, n, [0, 0, 1], 6.0, 50, sel)
Lim = np.where(pr.ids >= 0, L[np.maximum(pr.ids, 0)], -1)
seed = (Lim == 1) & ndi.binary_dilation(np.isin(pr.ids, np.flatnonzero(near)), iterations=1)
Mk = ndi.binary_dilation(seed, iterations=int(1.0 * 50))
base = hmap.biharm(pr.H, Mk); rel = pr.H - base
print("relief in seed pct", np.nanpercentile(rel[seed], [10, 50, 90]).round(3), "outside", np.nanpercentile(rel[Mk & ~seed], [10, 50, 90]).round(3))
cr = hmap.crease(pr.H, 50)
a = hmap.vis(pr.H); b = hmap.vis(rel, -0.1, 0.6); e = hmap.vis(cr, -3, 3)
for im in (a, b, e):
    hmap.contour(im, seed, (255, 120, 0)); hmap.contour(im, Mk, (0, 200, 0))
    hmap.contour(im, rel > 0.12, (0, 0, 255))
cv2.imwrite(out, np.concatenate([a, b, e], 1))
np.savez(out + ".npz", H=pr.H, rel=rel, seed=seed, Mk=Mk, ids=pr.ids)
