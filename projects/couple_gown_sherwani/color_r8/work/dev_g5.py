import sys; sys.path.insert(0,'.'); sys.path.insert(0,'work')
import numpy as np, cv2, r6, hmap, relief
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import g8_spots as S
z = dict(np.load('work/g5_r7.npz')); V,F,L = z['v'],z['f'],z['l']; cen=V[F].mean(1)
C = S.G5_C; n = np.array([-0.945, 0.133, -0.298]); n/=np.linalg.norm(n)
half, ppm, R = 4.5, 60, 3.5
thr = float(sys.argv[1]) if len(sys.argv) > 1 else 0.006
pr = hmap.Proj(V,F,C,n,[0,0,1],half,ppm, r6.ball(V,F,C,1.5*half+1.5,cen))
lab, ok = S.labmap(pr, L); W = pr.W
Hf = relief.fill_nan(pr.H)
hp = Hf - ndi.gaussian_filter(Hf, 0.05*ppm); E = ndi.gaussian_filter(np.abs(hp), 0.15*ppm); E[~ok]=0
print('E pct cheek-ish', np.percentile(E[ok & (lab==0)], [25,50,75,90]), 'black', np.percentile(E[ok&(lab==1)], [10,25,50]))
tex = E > thr
yy, xx = np.mgrid[:W,:W]; disk = np.hypot(xx-W/2, yy-W/2) < R*ppm
blk = ok & (lab==1)
cr = hmap.crease(pr.H, ppm, 0.04); crb = cv2.GaussianBlur(np.clip(cr,0,20),(0,0),1.0)
# markers: inside = black; outside = skin with low texture farther than 0.25 mm from any textured pixel
far = ndi.distance_transform_edt(~tex)/ppm > 0.25
mk = np.zeros((W,W), np.int32)
mk[(ok & (lab!=1) & far) | ~ok] = 1
mk[blk] = 2
WS = watershed(crb, mk) == 2
new = WS & ~blk & disk
gy, gx = np.gradient(ndi.gaussian_filter(Hf, 0.6), 1.0/ppm)
sh = np.clip((0.5*gx+0.5*gy+0.7)/np.sqrt(gx**2+gy**2+1)/np.sqrt(.99),0,1)
g = cv2.cvtColor((sh*255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
hmap.contour(g, blk, (0,0,255)); hmap.contour(g, WS & disk | blk, (0,255,0)); hmap.contour(g, disk, (255,0,0))
e = hmap.vis(E, 0, np.percentile(E[ok],98)); hmap.contour(e, tex, (0,255,0)); hmap.contour(e, blk, (0,0,255))
cv2.imwrite('work/g5_ws.jpg', np.concatenate([g, e], 1))
print('new mm2', new.sum()/ppm**2)
t_rim = float(sys.argv[2]) if len(sys.argv) > 2 else 0.008
dB = ndi.distance_transform_edt(~blk)/ppm
rim = (E > t_rim) & (dB < 1.0) & ok
M = blk | rim
M = ndi.binary_closing(M, iterations=int(0.3*ppm))
M = ndi.binary_fill_holes(M) & ok
M = ndi.gaussian_filter(M.astype(np.float32), 0.08*ppm) > 0.5
M = (M & disk) | blk
g2 = cv2.cvtColor((sh*255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
hmap.contour(g2, blk, (0,0,255)); hmap.contour(g2, M, (0,255,0)); hmap.contour(g2, disk, (255,0,0))
cv2.imwrite('work/g5_M.jpg', g2)
print('M new mm2', (M & ~blk).sum()/ppm**2)
t_low = float(sys.argv[3]) if len(sys.argv) > 3 else 0.003
texl = E > t_low
far2 = ndi.distance_transform_edt(~texl)/ppm > 0.3
mk = np.zeros((W,W), np.int32)
mk[(ok & (lab!=1) & far2) | ~ok] = 1
mk[blk | rim] = 2
WS2 = (watershed(crb, mk) == 2) & ok
WS2 = ndi.binary_opening(WS2, iterations=int(0.08*ppm))
WS2 = ndi.gaussian_filter(WS2.astype(np.float32), 0.06*ppm) > 0.5
M2 = (WS2 & disk) | blk
g3 = cv2.cvtColor((sh*255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
hmap.contour(g3, blk, (0,0,255)); hmap.contour(g3, M2, (0,255,0)); hmap.contour(g3, disk, (255,0,0)); hmap.contour(g3, far2, (255,0,255))
cv2.imwrite('work/g5_M2.jpg', g3)
print('M2 new mm2', (M2 & ~blk).sum()/ppm**2)
np.save('work/g5_M2.npy', M2)
