"""dev: B5 mouth-corner crease cells (yaw-20 map): ridge threshold, components, white share."""
import sys
sys.path.insert(0, '.'); sys.path.insert(0, 'work')
import numpy as np, cv2
from scipy import ndimage as ndi
import hmap, r6
import g8_spots as S
z = np.load('work/bmouth_r7.npz'); sub = {k: z[k] for k in z.files}
V, F, L = sub['v'], sub['f'], sub['l']
C = np.array([-9.6, -16.0, 85.2]); ppm = 160; half = 2.0
t = float(sys.argv[1]) if len(sys.argv) > 1 else 6.0
sc = float(sys.argv[2]) if len(sys.argv) > 2 else 0.03
pr = hmap.Proj(V, F, C, S.yaw_n(20), [0, 0, 1], half, ppm, None)
lab, ok = S.labmap(pr, L)
cr = hmap.crease(pr.H, ppm, sc); crb = cv2.GaussianBlur(np.clip(cr, 0, 40), (0, 0), 1.0)
ridge = crb > t
cells = ok & ~ridge
lb, n = ndi.label(cells)
cnt = np.bincount(lb.ravel(), minlength=n + 1); wcnt = np.bincount(lb.ravel(), (lab == 2).ravel(), minlength=n + 1)
share = wcnt / np.maximum(cnt, 1)
img = np.zeros(lab.shape + (3,), np.uint8)
rng = np.random.default_rng(0); col = rng.integers(60, 255, (n + 1, 3)).astype(np.uint8); col[0] = 0
img[:] = col[lb]
img[ridge] = (255, 255, 255)
hmap.contour(img, lab == 2, (0, 0, 255))
for i in range(1, n + 1):
    if cnt[i] > 50:
        ys, xs = np.nonzero(lb == i)
        cv2.putText(img, f'{i}:{share[i]:.2f}', (int(xs.mean()) - 20, int(ys.mean())), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1)
cv2.imwrite('work/b5_cells.jpg', np.concatenate([img, hmap.vis(np.clip(crb, 0, 30), 0, 15)], 1))
print('components', n)
for x, y in ((30, 142), (90, 200), (150, 275)):
    print('px', (x, y), np.round(pr.P[int(y * 160 / 120), int(x * 160 / 120)], 3))
