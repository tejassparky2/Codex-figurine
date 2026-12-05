"""dev: moustache texture energy (hair grooves) in the mouth frame, zoomed."""
import sys
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import r6, hmap, relief
from wb import crop_of

C = np.array([27.0, -18.6, 96.0])
sub = crop_of('groom', (27.2, -17.6, 96.2), 14.0)
V, F, L = sub['v'], sub['f'], sub['l']; cen = V[F].mean(1)
n = np.array([0.008, -0.997, -0.082]); n /= np.linalg.norm(n)
ppm = 80; half = 6.5
pr = hmap.Proj(V, F, C, n, [0, 0, 1], half, ppm)
ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
H = relief.fill_nan(pr.H)
hp = H - ndi.gaussian_filter(H, 0.12 * ppm)
en = ndi.gaussian_filter(hp ** 2, 0.2 * ppm)
en = np.sqrt(en)
cr = hmap.crease(pr.H, ppm, 0.05)
np.savez('work/g6b_map.npz', H=pr.H, ids=pr.ids, lab=lab, en=en, cr=cr, ppm=ppm, half=half, C=C, n=n)
print('energy pct', np.percentile(en[ok], [10, 50, 90, 99]))
pal = {0: (168, 186, 230), 1: (16, 14, 14), 2: (255, 255, 255), 3: (51, 204, 255), 4: (131, 76, 133), -1: (240, 240, 240)}
img = np.zeros(lab.shape + (3,), np.uint8)
for k, c in pal.items():
    img[lab == k] = c
e = hmap.vis(en, 0, np.percentile(en[ok], 97))
c = hmap.vis(np.clip(cr, 0, 20), 0, 6)
g = hmap.vis(pr.H)
for im in (e, c, g):
    hmap.contour(im, lab == 1, (0, 0, 255))
top = np.concatenate([img, g], 1); bot = np.concatenate([e, c], 1)
cv2.imwrite('work/g6b_maps.jpg', np.concatenate([top, bot], 0))
