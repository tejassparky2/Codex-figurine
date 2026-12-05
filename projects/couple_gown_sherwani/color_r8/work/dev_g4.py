import sys
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import hmap, relief
z = np.load('work/g4m2_map.npz'); H, ids, lab = z['H'], z['ids'], z['lab']; ppm = float(z['ppm'])
W = H.shape[0]; ok = ids >= 0
cr = hmap.crease(H, ppm, 0.04); crb = cv2.GaussianBlur(np.clip(cr, 0, 20), (0, 0), 1.0)
blk = lab == 1
lb, n = ndi.label(blk)
sizes = ndi.sum(blk, lb, range(1, n + 1))
big = [1 + i for i in np.argsort(sizes)[::-1][:2]]
P = []
for k in big:
    ys, xs = np.nonzero(lb == k); P.append((ys, xs))
# order: upper piece first
if P[0][0].mean() > P[1][0].mean():
    P = P[::-1]
(ya, xa), (yb, xb) = P
ia = np.argmax(ya); ib = np.argmin(yb)
pa = (int(np.median(xa[ya > ya.max() - 8])), int(ya.max())); pb = (int(np.median(xb[yb < yb.min() + 8])), int(yb.min()))
print('gap from', pa, 'to', pb, 'mm', (pb[1] - pa[1]) / ppm)
axis = np.zeros((W, W), np.uint8)
cv2.line(axis, (pa[0], pa[1] - 20), (pb[0], pb[1] + 20), 1, 3)
axis = axis.astype(bool)
dax = ndi.distance_transform_edt(~axis) / ppm
mk = np.zeros((W, W), np.int32)
mk[(dax > 0.35) | ~ok] = 1
mk[axis | blk] = 2
B = watershed(crb, mk) == 2
B &= ok
B = ndi.binary_opening(B, iterations=2)
lbB, k = ndi.label(B); B = lbB == 1 + int(np.argmax(ndi.sum(B, lbB, range(1, k + 1))))
Bs = ndi.gaussian_filter(B.astype(np.float32), 0.04 * ppm) > 0.5
print('B px', B.sum(), 'new px', (Bs & ~blk).sum(), 'mm2', (Bs & ~blk).sum() / ppm ** 2)
Hf = relief.fill_nan(H)
gy, gx = np.gradient(ndi.gaussian_filter(Hf, 0.6), 1.0 / ppm)
sh = np.clip((0.5 * gx + 0.5 * gy + 0.7) / np.sqrt(gx ** 2 + gy ** 2 + 1) / np.sqrt(.99), 0, 1)
g = cv2.cvtColor((sh * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
hmap.contour(g, blk, (0, 0, 255)); hmap.contour(g, Bs, (0, 255, 0))
e = hmap.vis(np.clip(crb, 0, 20), 0, 8); hmap.contour(e, Bs, (0, 255, 0))
cv2.imwrite('work/g4_dev.jpg', np.concatenate([g, e], 1))
np.save('work/g4_B.npy', Bs)
