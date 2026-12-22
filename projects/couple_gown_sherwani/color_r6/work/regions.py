"""crease regions at a view: regions.py part.npz X Y Z HALF PPM YAW ELEV THR out.jpg"""
import sys, numpy as np, cv2
from pathlib import Path
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import r6, hmap, snapview
a = sys.argv; d = r6.load(Path(a[1])); c = [float(x) for x in a[2:5]]; half = float(a[5]); ppm = int(a[6])
yaw, elev, thr = float(a[7]), float(a[8]), float(a[9])
V, F, L = d["v"], d["f"], d["l"]
sel = r6.ball(V, F, c, 1.6 * half)
pr = hmap.Proj(V, F, c, snapview.view_dir(yaw, elev), [0, 0, 1], half, ppm, sel)
ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
crb = snapview.crease_img(pr)
R = crb > thr
rg, nr = ndi.label(~R & ok)
area = ndi.sum(np.ones_like(rg), rg, range(1, nr + 1))
rng = np.random.default_rng(1); col = rng.integers(60, 255, (nr + 1, 3)).astype(np.uint8); col[0] = 0
img = col[rg]
big = np.flatnonzero(area > 400) + 1
for k in big:
    m = rg == k; bl = (lab[m] == r6.BLACK).mean(); yy, xx = np.nonzero(m)
    cv2.putText(img, f"{k}:{int(100*bl)}%", (int(xx.mean()) - 20, int(yy.mean())), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
hmap.contour(img, lab == r6.BLACK, (0, 0, 255), 1)
cv2.imwrite(a[10], img)
np.save(a[10] + ".npy", rg)
print(nr, "regions;", "big:", [(int(k), int(area[k - 1])) for k in big])
