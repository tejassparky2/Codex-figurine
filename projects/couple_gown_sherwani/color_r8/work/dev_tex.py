"""dev: hair-texture energy in a local map.  usage: dev_tex.py npz x,y,z YAW|n half ppm out thr [s_hp s_en]"""
import sys
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np, cv2
from scipy import ndimage as ndi
import hmap, relief, r6
a = sys.argv
z = np.load(a[1]); sub = {k: z[k] for k in z.files}
c = np.array([float(t) for t in a[2].split(',')])
if ',' in a[3]:
    n = np.array([float(t) for t in a[3].split(',')])
else:
    y = np.radians(float(a[3])); n = -np.array([np.sin(y), np.cos(y), 0.0])
n /= np.linalg.norm(n)
half, ppm, out, thr = float(a[4]), float(a[5]), a[6], float(a[7])
s_hp = float(a[8]) if len(a) > 8 else 0.05; s_en = float(a[9]) if len(a) > 9 else 0.12
V, F, L = sub['v'], sub['f'], sub['l']
pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, ppm, None)
ok = pr.ids >= 0
lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
Hf = relief.fill_nan(pr.H)
hp = Hf - ndi.gaussian_filter(Hf, s_hp * ppm)
E = ndi.gaussian_filter(np.abs(hp), s_en * ppm)
E[~ok] = 0
print('E pct', np.round(np.percentile(E[ok], [10, 50, 75, 90, 95]), 4))
gy, gx = np.gradient(ndi.gaussian_filter(Hf, 0.6), 1.0 / ppm)
sh = np.clip((0.5 * gx + 0.5 * gy + 0.7) / np.sqrt(gx ** 2 + gy ** 2 + 1) / np.sqrt(.99), 0, 1)
g = cv2.cvtColor((sh * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
hmap.contour(g, lab == 1, (0, 0, 255)); hmap.contour(g, E > thr, (0, 255, 0))
e = hmap.vis(E, 0, np.percentile(E[ok], 98)); hmap.contour(e, lab == 1, (0, 0, 255))
pal = {0: (168, 186, 230), 1: (16, 14, 14), 2: (255, 255, 255), 3: (51, 204, 255), 4: (131, 76, 133), -1: (240, 240, 240)}
img = np.zeros(lab.shape + (3,), np.uint8)
for k, col in pal.items():
    img[lab == k] = col
hmap.contour(img, E > thr, (0, 255, 0))
cv2.imwrite(out, np.concatenate([img, g, e], 1))
np.savez(out.replace('.jpg', '.npz'), E=E, lab=lab, H=pr.H, ids=pr.ids)
