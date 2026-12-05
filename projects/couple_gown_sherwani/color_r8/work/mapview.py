"""local height map of a crop: labels | hillshade (+label edges) | crease.  usage:
mapview.py PART x,y,z YAW|nx,ny,nz half ppm out_prefix [crop_r] [src npz]
YAW = camera yaw (Look convention: view dir (sin a, cos a, 0)); the map normal points to the camera."""
import sys
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np, cv2
from scipy import ndimage as ndi
import hmap, relief, r6
from wb import crop_of
a = sys.argv
part = a[1]; c = np.array([float(t) for t in a[2].split(',')])
if ',' in a[3]:
    n = np.array([float(t) for t in a[3].split(',')])
else:
    y = np.radians(float(a[3])); n = -np.array([np.sin(y), np.cos(y), 0.0])
n /= np.linalg.norm(n)
half = float(a[4]); ppm = float(a[5]); out = a[6]
cr_r = float(a[7]) if len(a) > 7 else 1.6 * half + 3
if len(a) > 8:
    z = np.load(a[8]); sub = {k: z[k] for k in z.files}
else:
    sub = crop_of(part, tuple(c), cr_r)
V, F, L = sub['v'], sub['f'], sub['l']
sel = None if len(a) > 9 and a[9] == "all" else r6.ball(V, F, c, 1.5 * half + 1.5)
pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, ppm, sel)
ok = pr.ids >= 0
lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
prot = np.where(ok, sub['protect'][np.maximum(pr.ids, 0)], False)
np.savez(out + '_map.npz', H=pr.H, ids=pr.ids, lab=lab, prot=prot, c=c, n=n, half=half, ppm=ppm)
pal = {0: (168, 186, 230), 1: (16, 14, 14), 2: (255, 255, 255), 3: (51, 204, 255), 4: (131, 76, 133), -1: (240, 240, 240)}
img = np.zeros(lab.shape + (3,), np.uint8)
for k, col in pal.items():
    img[lab == k] = col
Hf = relief.fill_nan(pr.H)
gy, gx = np.gradient(ndi.gaussian_filter(Hf, 0.6), 1.0 / ppm)
sh = np.clip((0.5 * gx + 0.5 * gy + 0.7) / np.sqrt(gx ** 2 + gy ** 2 + 1) / np.sqrt(.99), 0, 1)
g = cv2.cvtColor((sh * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
for k, col in ((1, (0, 0, 255)), (2, (255, 200, 0)), (3, (0, 200, 255))):
    hmap.contour(g, lab == k, col)
hmap.contour(g, prot, (0, 255, 0))
cr = hmap.crease(pr.H, ppm, 0.05); e = hmap.vis(np.clip(cr, 0, 20), 0, 8)
tiles = [img, g, e]
for t in tiles:
    for i in range(0, t.shape[1], int(ppm)):
        cv2.line(t, (i, 0), (i, 6), (0, 160, 0), 1)
        cv2.line(t, (0, i), (6, i), (0, 160, 0), 1)
cv2.imwrite(out + '.jpg', np.concatenate(tiles, 1))
print('W', pr.W, 'ppm', ppm)
