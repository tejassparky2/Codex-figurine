"""dev: moustache top edge in the g8 map: hillshade + fine groove energy, zoomed on the band."""
import sys
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import hmap, relief
import g8_moustache as G
from wb import crop_of
sub = crop_of('groom', (27.0, -18.0, 94.5), 16.0)
pr = G.make_map(sub)
L = sub['l']; ppm = G.PPM; W = pr.W
ok = pr.ids >= 0
lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
Hf = relief.fill_nan(pr.H)
np.savez('work/g6h_map.npz', H=pr.H, ids=pr.ids, lab=lab)
gy, gx = np.gradient(ndi.gaussian_filter(Hf, 0.6), 1.0 / ppm)
# hillshade, light from upper left
lx, ly, lz = -0.5, -0.5, 0.7
sh = (-gx * lx - gy * ly + lz) / np.sqrt(gx ** 2 + gy ** 2 + 1)
sh = np.clip(sh / np.sqrt(lx * lx + ly * ly + lz * lz), 0, 1)
for s in (0.03, 0.05):
    hp = Hf - ndi.gaussian_filter(Hf, s * ppm)
    E = ndi.gaussian_filter(np.abs(hp), 0.1 * ppm)
    np.save(f'work/g6h_E{int(s*100)}.npy', E)
y0, y1, x0, x1 = 420, 820, 120, 980
d = np.load('work/g6_d.npz')
img = (sh * 255).astype(np.uint8); img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
hmap.contour(img, lab == 1, (0, 0, 255))
E = np.load('work/g6h_E3.npy'); e = hmap.vis(E, 0, np.percentile(E[ok], 97)); hmap.contour(e, lab == 1, (0, 0, 255))
out = np.concatenate([img[y0:y1, x0:x1], e[y0:y1, x0:x1]], 0)
out = cv2.resize(out, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_NEAREST)
for i in range(0, out.shape[1], int(1.6 * ppm)):
    cv2.line(out, (i, 0), (i, 8), (0, 255, 255), 1)
cv2.imwrite('work/g6h.jpg', out)
print('ok')
