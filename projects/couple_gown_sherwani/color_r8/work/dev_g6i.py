"""dev: per column above the lip line: valley peaks (nose base, slab top) on the hillshade, with bottom and bottom-T."""
import sys
import numpy as np, cv2
from scipy import ndimage as ndi
from scipy.signal import find_peaks
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import hmap, relief
import g8_moustache as G
z = np.load('work/g6h_map.npz'); H, ids, lab = z['H'], z['ids'], z['lab']
ppm = G.PPM; W = H.shape[0]
Hf = relief.fill_nan(H)
gy, gx = np.gradient(ndi.gaussian_filter(Hf, 0.6), 1.0 / ppm)
lx, ly, lz = -0.5, -0.5, 0.7
sh = np.clip((-gx * lx - gy * ly + lz) / np.sqrt(gx ** 2 + gy ** 2 + 1) / np.sqrt(.99), 0, 1)
img = cv2.cvtColor((sh * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
sc = float(sys.argv[1]) if len(sys.argv) > 1 else 0.08
cr = hmap.crease(H, ppm, sc)
# lens / bottom as in design
cx, cy = 27.0, -18.5
import r6
class P: pass
# reuse pix via a fake: recompute from saved centre: simpler to rebuild lens from lab + seed found in design
seed = (int(W * 0.5), int(W * 0.57))
lb, n = ndi.label(lab == 0)
cnt = np.bincount(lb[int(W*0.5):int(W*0.62), int(W*0.3):int(W*0.7)].ravel())
cnt[0] = 0; k = int(np.argmax(cnt)); lens = lb == k
ys, xs = np.nonzero(lens); x0, x1 = xs.min(), xs.max()
print('lens', x0, x1, (lens.sum() / ppm ** 2))
cols = np.arange(x0 + 21, x1 - 20)
top = np.array([np.flatnonzero(lens[:, x]).min() for x in cols], float)
bs = ndi.gaussian_filter1d(top, 0.6 * ppm, mode='nearest')
for j, x in enumerate(cols):
    cv2.circle(img, (int(x), int(bs[j])), 0, (255, 0, 0), -1)
    for T, c in ((1.0, (0, 160, 255)), (1.4, (0, 220, 0))):
        cv2.circle(img, (int(x), int(bs[j] - T * ppm)), 0, c, -1)
    if j % 2:
        continue
    lo = int(bs[j] - 2.4 * ppm); hi = int(bs[j] - 0.5 * ppm)
    seg = cr[lo:hi, x]
    pk, pp = find_peaks(seg, height=1.0, prominence=0.8)
    for p in pk:
        v = seg[p]
        col = (0, 0, 255) if v > 3 else (255, 0, 255)
        cv2.circle(img, (int(x), lo + int(p)), 1, col, -1)
blk = lab == 1
hmap.contour(img, blk, (0, 255, 255))
y0, y1, xa, xb = 420, 820, 120, 980
out = cv2.resize(img[y0:y1, xa:xb], None, fx=1.6, fy=1.6, interpolation=cv2.INTER_NEAREST)
cv2.imwrite('work/g6i.jpg', out)
