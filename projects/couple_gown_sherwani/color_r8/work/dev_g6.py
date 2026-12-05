"""dev: the groom's moustache in a mouth frame: height map, relief over a thin-plate base, crease, current labels."""
import sys, json
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import r6, hmap, relief
from wb import crop_of

C = np.array([27.2, -17.6, 96.2])
sub = crop_of('groom', tuple(C), 14.0)
V, F, L = sub['v'], sub['f'], sub['l']; cen = V[F].mean(1)
near = r6.ball(V, F, C, 5.0, cen)
n = relief.frame_normal(V, F, near)
print('normal', np.round(n, 3))
ppm = 40; half = 11
pr = hmap.Proj(V, F, C, n, [0, 0, 1], half, ppm)
ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
np.savez('work/g6_map.npz', H=pr.H, ids=pr.ids, lab=lab, n=n, C=C, ppm=ppm, half=half)
pal = {0: (168, 186, 230), 1: (16, 14, 14), 2: (255, 255, 255), 3: (51, 204, 255), 4: (131, 76, 133), -1: (240, 240, 240)}
img = np.zeros(lab.shape + (3,), np.uint8)
for k, c in pal.items():
    img[lab == k] = c
g = hmap.vis(pr.H)
cr = hmap.crease(pr.H, ppm, 0.05); e = hmap.vis(np.clip(cr, 0, 20), 0, 6)
blk = (lab == 1)
for im in (g, e):
    hmap.contour(im, blk, (0, 0, 255))
cv2.imwrite('work/g6_maps.jpg', np.concatenate([img, g, e], 1))
print('W', pr.W)
