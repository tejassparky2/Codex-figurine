import sys
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import hmap, relief
z = np.load('work/g6b_map.npz'); H, lab, ppm = z['H'], z['lab'], float(z['ppm'])
ok = np.isfinite(H); Hf = relief.fill_nan(H)
for s in (0.04, 0.07):
    hp = Hf - ndi.gaussian_filter(Hf, s * ppm)
    E = ndi.gaussian_filter(np.abs(hp), 0.12 * ppm)
    np.save(f'work/g6_E{int(s*100)}.npy', E)
    p = np.percentile(E[ok], [50, 75, 90, 95, 98])
    print(s, p)
    v = hmap.vis(E, 0, p[-1])
    hmap.contour(v, lab == 1, (0, 0, 255))
    hmap.contour(v, E > p[1] * 1.5, (0, 255, 0))
    cv2.imwrite(f'work/g6d_E{int(s*100)}.jpg', v)
