import sys; sys.path.insert(0, '.')
import numpy as np, cv2
from scipy import ndimage as ndi
import r6, hmap, s_g7 as S
d = r6.load('work/st_g6/groom.npz'); c, n, g = S.frame(d)
pr, _ = S.proj(d, c, n)
ok = pr.ids >= 0; lab = np.where(ok, d['l'][np.maximum(pr.ids, 0)], -1)
N, _ = r6.normals(d['v'], d['f'])
Nf = N[np.maximum(pr.ids, 0)]
L = np.array([0.4, -0.3, 0.85]); L = L / np.linalg.norm(L)
# shade with a light from upper-left in frame space
lv = (Nf @ (pr.s * -0.5 + pr.u * 0.6 + pr.n * 0.6))
sh = np.clip(lv * 200 + 30, 0, 255).astype(np.uint8); sh[~ok] = 255
v = cv2.cvtColor(sh, cv2.COLOR_GRAY2BGR)
for cl, col in ((r6.GOLD, (0, 200, 255)), (r6.PURPLE, (200, 0, 200)), (r6.BLACK, (0, 0, 255))):
    hmap.contour(v, lab == cl, col, 1)
crop = v[40:330, 100:500]
cv2.imwrite('work/g7_topmap.jpg', cv2.resize(crop, None, fx=2.5, fy=2.5, interpolation=cv2.INTER_NEAREST))
