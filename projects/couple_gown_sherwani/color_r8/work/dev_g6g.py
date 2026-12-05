"""dev: sculpted moustache thickness per column (groove texture region above the lip line) in the g8 map."""
import sys
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import hmap, relief, r6
import g8_moustache as G
from wb import crop_of
sub = crop_of('groom', (27.0, -18.0, 94.5), 16.0)
pr = G.make_map(sub)
L = sub['l']; ppm = G.PPM; W = pr.W
ok = pr.ids >= 0
lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
Hf = relief.fill_nan(pr.H)
lap = cv2.Laplacian(ndi.gaussian_filter(Hf, 0.025 * ppm), cv2.CV_64F, ksize=3) * ppm * ppm / 4
gro = ndi.gaussian_filter(np.abs(lap), 0.12 * ppm)
lap2 = cv2.Laplacian(ndi.gaussian_filter(Hf, 0.12 * ppm), cv2.CV_64F, ksize=3) * ppm * ppm / 4
big = ndi.gaussian_filter(np.abs(lap2), 0.12 * ppm)
g = gro - big
cx, cy, _ = pr.pix(G.LIPS[None])
lb, n = ndi.label(lab == 0); lens = lb == lb[int(cy[0]), int(cx[0])]
ys, xs = np.nonzero(lens); x0, x1 = xs.min(), xs.max()
print('W', W, 'lens cols', x0, x1, 'mm', (x1 - x0) / ppm)
ref = np.percentile(g[ok & ~lens], [50, 75, 90])
print('g pct', ref)
thr = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
blk = lab == 1
rows = []
for x in range(x0 + 20, x1 - 20, 30):
    col = lens[:, x]; t = np.flatnonzero(col).min()
    prof = g[:t, x]
    # walk up from the lip line while groove energy > thr (allow gaps < 0.15 mm)
    y = t - 1; gap = 0; top = t
    while y > 0 and y > t - 3.0 * ppm:
        if prof[y] > thr:
            top = y; gap = 0
        else:
            gap += 1
            if gap > 0.15 * ppm:
                break
        y -= 1
    bt = np.flatnonzero(blk[:t, x])
    btop = bt[bt > t - 3 * ppm].min() if len(bt[bt > t - 3 * ppm]) else t
    rows.append((x, (x - x0) / ppm, (t - top) / ppm, (t - btop) / ppm))
    print(f'x {x:5d} {((x - x0) / ppm):5.2f} mm  groove {(t - top) / ppm:5.2f}  r7black {(t - btop) / ppm:5.2f}')
v = hmap.vis(np.clip(g, 0, None), 0, np.percentile(g[ok], 98))
hmap.contour(v, g > thr, (0, 255, 0)); hmap.contour(v, blk, (0, 0, 255)); hmap.contour(v, lens, (255, 0, 0))
cv2.imwrite('work/g6g_gro.jpg', v)
