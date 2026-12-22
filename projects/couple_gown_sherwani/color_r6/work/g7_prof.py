import sys; sys.path.insert(0, '.')
import numpy as np
from scipy import ndimage as ndi
import r6, hmap, s_g7 as S
d = r6.load('work/st_g6/groom.npz')
c, n, g = S.frame(d); pr, sel = S.proj(d, c, n)
ok = pr.ids >= 0; lab = np.where(ok, d['l'][np.maximum(pr.ids, 0)], -1)
crb = S.crease_img(pr); ring = ndi.binary_fill_holes(lab == r6.GOLD); cy, cx = np.argwhere(ring).mean(0)
e_in, _ = S.ring_fit(crb, 105, 160, cx, cy)
import cv2
from skimage.segmentation import watershed
e_out, _ = S.ring_fit(crb, 158, 215, *e_in[0])
mk = np.zeros(crb.shape, np.int32); mk[~S.ell_mask(crb.shape, e_out, 20) | ~ok] = 1; mk[S.ell_mask(crb.shape, e_in, 15)] = 2
B_ws = ndi.binary_fill_holes(watershed(crb, mk) == 2); e_case, _ = S.ell_robust(B_ws); B_case = S.ell_mask(crb.shape, e_case)
base = hmap.biharm(pr.H, ndi.binary_dilation(B_case, iterations=30) & ok); rel = pr.H - base
(x0, y0), _, _ = e_in
for ang in range(0, 360, 30):
    a = np.radians(ang); r = np.arange(100, 215, 5)
    xs = x0 + r * np.cos(a); ys = y0 + r * np.sin(a)
    v = ndi.map_coordinates(np.nan_to_num(rel), [ys, xs], order=1)
    print(ang, ' '.join(f'{q:.2f}' for q in v))
print('r px:', ' '.join(str(q) for q in range(100, 215, 5)))
