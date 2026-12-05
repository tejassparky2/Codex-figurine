"""dev: sculpted moustache = band of hair grooves above the upper lip; per-column top / bottom of the groove band."""
import sys
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import hmap, relief

z = np.load('work/g6b_map.npz')
H, lab, ppm = z['H'], z['lab'], float(z['ppm'])
ok = np.isfinite(H)
Hf = relief.fill_nan(H)
lap = cv2.Laplacian(ndi.gaussian_filter(Hf, 0.025 * ppm), cv2.CV_64F, ksize=3) * ppm * ppm / 4
gro = ndi.gaussian_filter(np.abs(lap), 0.12 * ppm)
# smooth-surface curvature (nose, lip crease) at a large scale: subtract so only fine grooves stay
lap2 = cv2.Laplacian(ndi.gaussian_filter(Hf, 0.12 * ppm), cv2.CV_64F, ksize=3) * ppm * ppm / 4
big = ndi.gaussian_filter(np.abs(lap2), 0.12 * ppm)
g = gro - 1.0 * big
np.save('work/g6_gro.npy', g)
print('gro pct', np.percentile(g[ok], [50, 80, 90, 95, 99]))
v = hmap.vis(g, 0, np.percentile(g[ok], 98))
hmap.contour(v, lab == 1, (0, 0, 255))
cv2.imwrite('work/g6c_gro.jpg', v)
