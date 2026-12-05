import numpy as np, cv2, sys
from scipy import ndimage as ndi
import r6, hmap, relief
import watch_lib as W
d = r6.load('../fast_b0/parts130/groom.npz')
V,F,L = d['v'],d['f'],d['l']; cen=V[F].mean(1)
c0 = np.array([37.0,-20.1,50.3])
g = r6.ball(V,F,c0,1.8,cen)
n = relief.frame_normal(V,F,g); print('n', n.round(3))
pr, sel = W.proj(d, c0, n)
crb = W.crease_img(pr)
ok = pr.ids>=0; lab = np.where(ok, L[np.maximum(pr.ids,0)], -1)
v = cv2.cvtColor(np.clip(crb*30,0,255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
h = hmap.vis(pr.H)
pal = np.array([[168,186,230],[16,14,14],[255,255,255],[51,204,255],[131,76,133]],np.uint8)
li = np.full(lab.shape+(3,),240,np.uint8); li[ok]=pal[lab[ok]]
cv2.imwrite('work/watch_probe.jpg', np.concatenate([h,v,li],1))
print(pr.W)
