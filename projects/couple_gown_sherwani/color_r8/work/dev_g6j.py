"""dev: horizontal valleys (Hessian, valley running within 35 deg of the lip line) = nose base + slab top; long chains only."""
import sys
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import hmap, relief
import g8_moustache as G
z = np.load('work/g6h_map.npz'); H, ids, lab = z['H'], z['ids'], z['lab']
ppm = G.PPM; W = H.shape[0]
Hf = relief.fill_nan(H)
sc = float(sys.argv[1]) if len(sys.argv) > 1 else 0.08
thr = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
sm = ndi.gaussian_filter(Hf, sc * ppm)
Hy, Hx = np.gradient(sm, 1.0 / ppm)
Hyy, Hyx = np.gradient(Hy, 1.0 / ppm); Hxy, Hxx = np.gradient(Hx, 1.0 / ppm)
# eigen of [[Hxx,Hxy],[Hxy,Hyy]]
tr = Hxx + Hyy; det = Hxx * Hyy - Hxy ** 2
disc = np.sqrt(np.maximum(tr ** 2 / 4 - det, 0))
l1 = tr / 2 + disc                      # largest (valley: > 0)
# eigenvector for l1: (Hxy, l1 - Hxx)
vx = Hxy; vy = l1 - Hxx
nrm = np.hypot(vx, vy) + 1e-12
across_y = np.abs(vy) / nrm             # 1 = valley runs horizontally
val = (l1 > thr) & (across_y > 0.82)
# thin to the valley line: local max of l1 along y
mx = ndi.maximum_filter1d(l1, int(0.12 * ppm) | 1, axis=0)
line = val & (l1 >= mx)
lb, n = ndi.label(ndi.binary_dilation(line, iterations=2))
sizes = ndi.sum(line, lb, np.arange(1, n + 1))
ext = ndi.find_objects(lb)
keep = np.zeros(n + 1, bool)
for i, s in enumerate(ext):
    if s is None: continue
    wx = (s[1].stop - s[1].start) / ppm
    if wx > 0.8:
        keep[i + 1] = True
chain = line & keep[lb]
np.save('work/g6j_chain.npy', chain)
gy, gx = np.gradient(ndi.gaussian_filter(Hf, 0.6), 1.0 / ppm)
lx, ly, lz = -0.5, -0.5, 0.7
sh = np.clip((-gx * lx - gy * ly + lz) / np.sqrt(gx ** 2 + gy ** 2 + 1) / np.sqrt(.99), 0, 1)
img = cv2.cvtColor((sh * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
img[line & ~chain] = (255, 0, 255)
img[chain] = (0, 0, 255)
hmap.contour(img, lab == 1, (0, 255, 255))
y0, y1, xa, xb = 420, 820, 120, 980
cv2.imwrite('work/g6j.jpg', cv2.resize(img[y0:y1, xa:xb], None, fx=1.6, fy=1.6, interpolation=cv2.INTER_NEAREST))
