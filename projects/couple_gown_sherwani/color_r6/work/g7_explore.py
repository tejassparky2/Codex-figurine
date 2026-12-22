import sys; sys.path.insert(0, '.')
import numpy as np, cv2
from scipy import ndimage as ndi
import r6, hmap, relief
d = r6.load('work/st_g6/groom.npz'); V, F, L = d['v'], d['f'], d['l']
cen = V[F].mean(1)
c0 = np.array([37.0, -20.1, 50.3])
near = r6.ball(V, F, c0, 2.5, cen)
g = near & (L == r6.GOLD)
print('gold faces', g.sum())
c = cen[g].mean(0)
n = relief.frame_normal(V, F, g)
print('centre', c.round(3), 'normal', n.round(3))
half, ppm = 3.2, 100
sel = r6.ball(V, F, c, 7, cen)
pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, ppm, sel)
ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
lab = np.where(ok, L[fid], 9)
cr = hmap.crease(pr.H, ppm, 0.03)
np.savez('work/g7_map.npz', H=pr.H, lab=lab, cr=cr, c=c, n=n, s=pr.s, u=pr.u)
a = hmap.vis(pr.H); e = hmap.vis(np.clip(cr, 0, 20), 0, 8)
col = np.array([[168,186,230],[16,14,14],[255,255,255],[51,204,255],[131,76,133]] + [[0,0,0]]*5, np.uint8)
lb = col[np.clip(lab, 0, 9)]
cv2.imwrite('work/g7_map.jpg', np.concatenate([a, e, lb], 1))
