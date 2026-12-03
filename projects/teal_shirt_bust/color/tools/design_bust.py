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
# Round 3 (owner 2026-12-03 "Is head direction is different from eyes direction i want them to be same"):
# the eyes look where the head looks. The head's mirror plane, fitted on the face (z 76-104, front): midline
# x 0.375 at y 0, turned 1.75 deg toward +x. Irises sit mirror-symmetric about that plane at the mean of the
# two openings' centres (head frame), at the front of the eyeball. r2 used GAZE 0.58 from the -x corner for
# both eyes: 0.18 / 0.14 mm further toward +x than the head (gaze fraction now 0.554 / 0.557).
HEAD_MID, HEAD_TURN = 0.375, np.radians(1.75)
_V = np.load('printable.npz')['v']
def ysurf(px, pz):
    s = (np.abs(_V[:, 0] - px) < 0.25) & (np.abs(_V[:, 2] - pz) < 0.25); return _V[s, 1].min()
def head_u(px, pz): return (px - HEAD_MID)*np.cos(HEAD_TURN) + ysurf(px, pz)*np.sin(HEAD_TURN)
# Round 2 (owner 2026-12-04 "It's good can you fix the eyes"; art: almond eyes, round iris, solid dark upper lash):
#  * white opening down to the lower lid edge (LOW_DROP at the middle, 0 at the corners)
#  * round iris: r = IRIS_K x opening height (diameter 1.16 h), resting on the lower lid, top under the upper lid
#    (r1 used 0.8 h: clipped top and bottom it printed as a flat black block)
#  * solid upper lash ON the lid margin above the white, LASH thick at the outer corner -> 45 % at the inner corner,
#    a short flick past the outer corner, touching the white (r1: 0.22 mm, broken, a white sliver above the eye white)
LOW_DROP, IRIS_K, LASH, WING = 0.20, 0.58, 0.40, 0.55
for e in EYES:
    A, B = np.array(e['A']), np.array(e['B'])
    e['cu'] = curve([A] + e['U'] + [B], 3); e['cl0'] = curve([A] + e['D'] + [B], 3)
    xa, xb = sorted([A[0], B[0]]); e['xa'], e['xb'] = xa, xb
    e['lo'] = lambda X, e=e: np.polyval(e['cl0'], X) - LOW_DROP*np.sin(np.pi*np.clip((X - e['xa'])/(e['xb'] - e['xa']), 0, 1))
    e['ix'] = None
HALF = np.mean([abs(np.mean([head_u(*e['A']), head_u(*e['B'])])) for e in EYES])
for e in EYES:
    u = HALF*np.sign(e['A'][0]); xi = HEAD_MID + u
    for _ in range(3):
        xi = HEAD_MID + (u - ysurf(xi, np.mean([e['A'][1], e['B'][1]]))*np.sin(HEAD_TURN))/np.cos(HEAD_TURN)
    e['ix'] = xi; print('eye %s: iris x %.2f, gaze fraction %.3f' % (e['n'], xi, (xi - e['xa'])/(e['xb'] - e['xa'])))
    up, lo = np.polyval(e['cu'], e['ix']), e['lo'](e['ix']); e['h'] = up - lo; e['lo_i'] = lo
R = IRIS_K*np.mean([e['h'] for e in EYES])
for e in EYES:
    A, B = np.array(e['A']), np.array(e['B']); xa, xb = e['xa'], e['xb']
    e['iz'] = e['lo_i'] + R - 0.06                       # rests on the lower lid, the upper lid covers the top
    sel = box(xa - 1.0, xb + 1.0, min(A[1], B[1]) - 1.6, max(A[1], B[1]) + 1.8)
    cuX = np.polyval(e['cu'], XX)
    opening = sel & (XX > xa) & (XX < xb) & (ZZ < cuX) & (ZZ > e['lo'](XX))
    iris = opening & ((XX - e['ix'])**2 + (ZZ - e['iz'])**2 < R**2)
    outer_x = A[0]; sgn = np.sign(A[0] - B[0])          # +1 if the outer corner is on +x
    s_out = np.clip((XX - B[0])/(A[0] - B[0]), 0, 1)     # 0 at the inner corner, 1 at the outer corner
    t = LASH*(0.45 + 0.55*s_out**0.8)*np.clip(s_out/0.15, 0, 1)**0.6   # tapers to a point at the inner corner
    lash = sel & (XX > xa) & (XX < xb) & (ZZ >= cuX - 0.05) & (ZZ < cuX + t)
    u = (XX - outer_x)*sgn                               # past the outer corner: a short tapering flick along the lid
    zc = np.polyval(e['cu'], XX) + (u/WING)*0.10                # along the lid line, extrapolated, lifting slightly
    wing = sel & (u >= 0) & (u < WING) & (ZZ > zc) & (ZZ < zc + LASH*(1 - u/WING))
    lash |= wing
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
