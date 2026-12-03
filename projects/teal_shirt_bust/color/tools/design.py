"""Cap bust face design at 80 px/mm (front camera of facecam.py: col = (x+24)*80, row = (112-z)*80).
Writes r2/face_cls.npy (labels to paint, -1 = leave) and r2/face-design.png. Labels: 0 skin, 1 black, 2 white, 3 blue.
  * all class boundaries smoothed (one-hot Gaussian, sigma 0.2 mm): hairline, cap edge, collar
  * brows: from the texture's darker brow band (blurred), refitted as smooth shapes (follow the sculpt/texture brow)
  * eyes (semi-realistic rule): traced opening white, round dark iris clipped by the lids (r = max(texture iris, 0.7 x
    opening height)), 0.22 mm upper lash line, no catchlight
  * teeth: one smooth white crescent traced on r2/m.png; lips and mouth corners skin (never black)"""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from matplotlib.path import Path as MPath
from PIL import Image
X0, Z1, PPM = -24, 112, 80
ids = np.load('r2/face_id.npy'); H, W = ids.shape
lab3 = np.load('r2/final2.npy').astype(int)
L = np.where(ids >= 0, lab3[np.clip(ids, 0, None)], -1)
XX, ZZ = np.meshgrid((np.arange(W) + .5)/PPM + X0, Z1 - (np.arange(H) + .5)/PPM)
def box(x0, x1, z0, z1): return (XX >= x0) & (XX <= x1) & (ZZ >= z0) & (ZZ <= z1)
K = 5; Lb = np.where(L >= 0, L, 4)
P = np.stack([ndi.gaussian_filter((Lb == k).astype('f4'), 0.20*PPM) for k in range(K)])
cls = P.argmax(0); cls[(L < 0) | (cls == 4)] = -1

# brows from the texture: darker-than-skin band, blurred, inside each brow window; refit as a smooth shape
tex = np.asarray(Image.open('r2/face-tex.png').convert('RGB')).astype(float); lum = tex @ [0.299, 0.587, 0.114]
for name, b in [('R', (-15.5, -3.6, 89.9, 94.2)), ('L', (3.0, 15.0, 89.7, 94.2))]:
    win = box(*b) & (cls >= 0)
    sk = np.median(lum[box(b[0], b[1], 85.5, 86.5) & (cls == 0)])
    dark = ndi.gaussian_filter(lum, 0.25*PPM) < sk - 28
    m = win & dark; lb, n = ndi.label(m); sz = ndi.sum(m, lb, range(1, n + 1)); comp = lb == (np.argmax(sz) + 1)
    px, pz = XX[comp], ZZ[comp]; mx, mz = px.mean(), pz.mean(); ev, evec = np.linalg.eigh(np.cov(np.c_[px - mx, pz - mz].T))
    a = evec[:, 1] * (1 if evec[0, 1] > 0 else -1); nr = np.array([-a[1], a[0]])
    u = (px - mx)*a[0] + (pz - mz)*a[1]; v = (px - mx)*nr[0] + (pz - mz)*nr[1]
    bins = np.round(u/0.05).astype(int); ub, top, bot = [], [], []
    for k in np.unique(bins):
        s = bins == k
        if s.sum() >= 4: ub.append(k*0.05); top.append(np.percentile(v[s], 96)); bot.append(np.percentile(v[s], 4))
    ub, top, bot = map(np.array, (ub, top, bot)); u0, u1 = ub.min() + 0.1, ub.max() - 0.1
    cc = np.polyfit(ub, (top + bot)/2, 3); tt = np.polyfit(ub, np.clip((top - bot)/2, 0.1, None), 2)
    U = (XX - mx)*a[0] + (ZZ - mz)*a[1]; Vv = (XX - mx)*nr[0] + (ZZ - mz)*nr[1]
    th = np.clip(np.polyval(tt, U), 0.12, 0.9) * np.sqrt(np.clip(np.minimum(U - u0, u1 - U)/0.35, 0, 1))
    brow = win & (np.abs(Vv - np.polyval(cc, U)) < th) & (U > u0) & (U < u1)
    cls[win & (cls == 1) & ~brow & box(b[0], b[1], b[2], b[3] - 0.0) & (ZZ < 94.0)] = 0
    cls[brow] = 1
    print('brow %s: %.2f mm2, length %.2f mm, max thickness %.2f mm (skin lum %.0f)' % (name, brow.sum()/PPM**2, u1 - u0, 2*th[brow].max(), sk))

# eyes: corners A (outer) and B (inner), points on the upper and lower lid near the middle, iris centre and texture iris r
EYES = [dict(n='R', A=(-11.81, 87.44), B=(-5.00, 87.75), U=(-8.0, 89.06), D=(-8.25, 86.90), I=(-7.94, 88.00), r=1.40),
        dict(n='L', A=(10.50, 87.88), B=(4.50, 87.88), U=(7.13, 89.38), D=(7.13, 87.38), I=(7.31, 88.38), r=1.38)]
def bez(A, C, B, t): return ((1 - t)**2)[:, None]*A + (2*(1 - t)*t)[:, None]*C + (t**2)[:, None]*B
for e in EYES:
    A, B, Up, Dn, I = (np.array(e[k], float) for k in 'ABUDI')
    mid = (A + B)/2; up = bez(A, 2*Up - mid, B, np.linspace(0, 1, 300)); lo = bez(A, 2*Dn - mid, B, np.linspace(0, 1, 300))
    sel = box(min(A[0], B[0]) - 0.8, max(A[0], B[0]) + 0.8, min(A[1], B[1]) - 1.6, max(A[1], B[1]) + 1.8)
    pts = np.c_[XX[sel], ZZ[sel]]
    opening = np.zeros_like(sel); opening[sel] = MPath(np.r_[up, lo[::-1]]).contains_points(pts)
    ax = (B - A)/np.linalg.norm(B - A); nr = np.array([-ax[1], ax[0]])
    if nr[1] < 0: nr = -nr
    ou = (XX[opening] - I[0])*ax[0] + (ZZ[opening] - I[1])*ax[1]; ov = (XX[opening] - I[0])*nr[0] + (ZZ[opening] - I[1])*nr[1]
    h = np.ptp(ov[np.abs(ou) < 0.05]); R = max(e['r'], 0.7*h)
    iris = opening & ((XX - I[0])**2 + (ZZ - I[1])**2 < R**2)
    upf = bez(A, 2*Up - mid, B, np.linspace(0, 1, 1000)); d, j = cKDTree(upf).query(pts); tpar = j/999.0
    taper = np.clip((1 - tpar)/0.3, 0, 1)**0.7
    ins = opening[sel]
    lash_s = np.where(ins, d < 0.10*np.maximum(taper, 0.35), d < 0.14*taper) & (d < 0.3)
    lash = np.zeros_like(sel); lash[sel] = lash_s
    vrel = (XX - mid[0])*nr[0] + (ZZ - mid[1])*nr[1]; lash &= ~(~opening & (vrel < 0))
    dist_open = ndi.distance_transform_edt(~opening)/PPM
    cls[sel & np.isin(cls, [1, 2]) & ~opening & (dist_open < 0.6) & ~lash] = 0
    cls[opening] = 2; cls[iris] = 1; cls[lash] = 1
    print('eye %s: opening %.2f x %.2f mm, iris r %.2f, white %.2f mm2, iris %.2f mm2, lash %.2f mm2' % (
        e['n'], np.linalg.norm(B - A), h, R, (opening & ~iris & ~lash).sum()/PPM**2, (iris & ~lash).sum()/PPM**2, lash.sum()/PPM**2))

# teeth crescent (traced on r2/m.png; corners pinned), the rest of the mouth window skin
TU = np.array([(-6.6, 72.9), (-5, 72.95), (-3, 72.65), (-1, 72.4), (0, 72.4), (1, 72.55), (2, 72.75), (4, 73.1), (5.7, 73.4)])
TL = np.array([(-6.6, 72.9), (-6, 72.0), (-4.5, 71.4), (-3, 71.0), (-1, 70.75), (0, 70.75), (1, 70.85), (2, 71.0), (3.5, 71.5), (5, 72.1), (5.7, 73.4)])
wu = np.r_[50, np.ones(len(TU) - 2), 50]; wl = np.r_[50, np.ones(len(TL) - 2), 50]
cu = np.polyfit(TU[:, 0], TU[:, 1], 4, w=wu); cl = np.polyfit(TL[:, 0], TL[:, 1], 4, w=wl)
mw = box(-10, 9.5, 68.5, 76)
cls[mw & np.isin(cls, [1, 2])] = 0
teeth = mw & (XX > TU[0, 0]) & (XX < TU[-1, 0]) & (ZZ < np.polyval(cu, XX)) & (ZZ > np.polyval(cl, XX))
cls[teeth] = 2; print('teeth crescent %.2f mm2' % (teeth.sum()/PPM**2))
np.save('r2/face_cls.npy', cls.astype('i1'))
PAL = np.array([[222, 164, 133], [14, 14, 16], [241, 236, 225], [1, 56, 123], [255, 255, 255]], 'u1')
Image.fromarray(PAL[np.where(cls >= 0, cls, 4)]).save('r2/face-design.png'); print('saved')
