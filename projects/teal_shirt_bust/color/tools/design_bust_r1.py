"""teal_shirt_bust face design on the front camera (r2/face_id.npy: col = (x+24)*80, row = (112-z)*80).
Labels 0 skin, 1 black, 2 white, 3 green, 4 gold. Writes r2/face_cls.npy (-1 = leave), r2/face-design.png, pre.npy.
  * all class boundaries smoothed (one-hot Gaussian, sigma 0.2 mm): hairline, beard, brows, collar
  * eyes (semi-realistic rule 4.10), traced on the clay (renders/eyeR.png, eyeL.png): white = sculpted opening,
    black iris r = 0.8 x mean opening height at the iris, same r and same gaze fraction in both eyes, clipped by the
    lids, 0.22 mm upper lash, no catchlight
  * teeth: one smooth white crescent pinned at the corners (renders/mouth.png); lips and mouth corners skin"""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from matplotlib.path import Path as MPath
from PIL import Image
X0, Z1, PPM = -24, 112, 80
ids = np.load('r2/face_id.npy'); H, W = ids.shape
lab3 = np.load('clean.npy').astype(int)
L = np.where(ids >= 0, lab3[np.clip(ids, 0, None)], -1)
XX, ZZ = np.meshgrid((np.arange(W) + .5)/PPM + X0, Z1 - (np.arange(H) + .5)/PPM)
def box(x0, x1, z0, z1): return (XX >= x0) & (XX <= x1) & (ZZ >= z0) & (ZZ <= z1)
K = 6; Lb = np.where(L >= 0, L, 5)
P = np.stack([ndi.gaussian_filter((Lb == k).astype('f4'), 0.20*PPM) for k in range(K)])
cls = P.argmax(0); cls[(L < 0) | (cls == 5)] = -1; del P

def curve(pts, deg):
    pts = np.asarray(pts, float); w = np.ones(len(pts)); w[[0, -1]] = 50
    return np.polyfit(pts[:, 0], pts[:, 1], deg, w=w)
EYES = [dict(n='R', A=(-9.0, 92.38), B=(-2.17, 92.0),
             U=[(-7.42, 92.71), (-6.0, 92.9), (-4.33, 92.92), (-3.08, 92.63)],
             D=[(-8.25, 92.04), (-6.83, 91.58), (-5.17, 91.46), (-3.5, 91.67)]),
        dict(n='L', A=(9.42, 92.58), B=(3.17, 92.04),
             U=[(5.17, 93.21), (6.83, 93.2), (8.5, 93.0)],
             D=[(4.33, 92.13), (6.0, 91.88), (7.25, 91.88), (8.5, 92.13)])]
GAZE = 0.58                                   # iris centre as a fraction from the -x corner to the +x corner (both look the same way; sculpted domes 0.555 / 0.61)
for e in EYES:
    A, B = np.array(e['A']), np.array(e['B'])
    e['cu'] = curve([A] + e['U'] + [B], 3); e['cl'] = curve([A] + e['D'] + [B], 3)
    e['ix'] = min(A[0], B[0]) + GAZE*abs(B[0] - A[0])
    up, lo = np.polyval(e['cu'], e['ix']), np.polyval(e['cl'], e['ix']); e['iz'] = (up + lo)/2; e['h'] = up - lo
R = 0.8*np.mean([e['h'] for e in EYES])
for e in EYES:
    A, B = np.array(e['A']), np.array(e['B']); xa, xb = sorted([A[0], B[0]])
    sel = box(xa - 0.8, xb + 0.8, min(A[1], B[1]) - 1.6, max(A[1], B[1]) + 1.8)
    opening = sel & (XX > xa) & (XX < xb) & (ZZ < np.polyval(e['cu'], XX)) & (ZZ > np.polyval(e['cl'], XX))
    iris = opening & ((XX - e['ix'])**2 + (ZZ - e['iz'])**2 < R**2)
    xs = np.linspace(A[0], B[0], 1000); upf = np.c_[xs, np.polyval(e['cu'], xs)]
    pts = np.c_[XX[sel], ZZ[sel]]; d, j = cKDTree(upf).query(pts); tpar = j/999.0
    taper = np.clip((1 - tpar)/0.3, 0, 1)**0.7           # full at the outer corner, thinning to the inner corner
    ins = opening[sel]
    lash_s = np.where(ins, d < 0.10*np.maximum(taper, 0.35), (d < 0.14*taper) & (j > 2)) & (d < 0.3)
    lash = np.zeros_like(sel); lash[sel] = lash_s
    lash &= ~(~opening & (ZZ < np.polyval(e['cl'], XX) + 0.05))
    dist_open = ndi.distance_transform_edt(~opening)/PPM
    cls[sel & np.isin(cls, [1, 2]) & ~opening & (dist_open < 0.6) & ~lash] = 0
    cls[opening] = 2; cls[iris] = 1; cls[lash] = 1
    print('eye %s: corners %.2f mm apart, opening at iris %.2f mm, iris centre (%.2f, %.2f) r %.2f; white %.2f mm2, iris %.2f mm2, lash %.2f mm2' % (
        e['n'], np.linalg.norm(B - A), e['h'], e['ix'], e['iz'], R, (opening & ~iris & ~lash).sum()/PPM**2,
        (iris & ~lash).sum()/PPM**2, lash.sum()/PPM**2))

TU = [(-4.2, 80.85), (-3, 81.2), (-1, 81.35), (1, 81.4), (3, 81.45), (4.5, 81.45), (5.3, 81.3)]
TL = [(-4.2, 80.85), (-3, 80.42), (-1, 80.22), (1, 80.2), (3, 80.3), (4.5, 80.6), (5.3, 81.3)]
cu, cl = curve(TU, 4), curve(TL, 4)
mw = (XX > -4.8) & (XX < 5.9) & (ZZ < np.polyval(cu, np.clip(XX, -4.2, 5.3)) + 0.35) & (ZZ > np.polyval(cl, np.clip(XX, -4.2, 5.3)) - 0.6)
cls[mw & np.isin(cls, [1, 2])] = 0
mb = box(-6.5, 7.5, 79.0, 83.0) & np.isin(cls, [0, 1])       # round the moustache where the clearing box cut it
sm = ndi.gaussian_filter((cls == 1).astype('f4'), 0.25*PPM) > 0.5
cls[mb] = np.where(sm[mb], 1, 0)
teeth = (XX > -4.2) & (XX < 5.3) & (ZZ < np.polyval(cu, XX)) & (ZZ > np.polyval(cl, XX))
cls[teeth] = 2; print('teeth crescent %.2f mm2, max height %.2f mm' % (teeth.sum()/PPM**2, (np.polyval(cu, np.linspace(-4, 5, 200)) - np.polyval(cl, np.linspace(-4, 5, 200))).max()))
np.save('r2/face_cls.npy', cls.astype('i1'))
PAL = np.array([[222, 164, 133], [14, 14, 16], [245, 245, 240], [75, 83, 32], [255, 204, 51], [255, 255, 255]], 'u1')
Image.fromarray(PAL[np.where(cls >= 0, cls, 5)]).save('r2/face-design.png')
# per-face vote of the design onto the mesh -> pre.npy (input to contour_split)
ok = (ids >= 0) & (cls >= 0); n = len(lab3)
cnt = np.zeros((n, 5)); np.add.at(cnt, (ids[ok], cls[ok]), 1)
zz_ = np.load('printable.npz'); T = zz_['v'][zz_['f']]; Nf = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
front = Nf[:, 1] < -0.25*np.linalg.norm(Nf, axis=1)       # only faces that face the camera: silhouettes keep their 3-D label
seen = (cnt.sum(1) > 0) & front; pre = lab3.copy(); pre[seen] = cnt[seen].argmax(1)
np.save('pre.npy', pre.astype('u1')); print('pre.npy: %d faces voted, %d changed' % (seen.sum(), (pre != lab3).sum()))
