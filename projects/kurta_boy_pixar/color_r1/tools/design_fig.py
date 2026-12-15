"""kurta_boy_pixar copy of white_tee_jeans/color/tools/design_fig.py: camera, eye/brow boxes, LASH 0.50 (150 mm) changed;
no teeth (closed smile): the teeth crescent block is replaced by "mouth window white/black -> skin" (RULES 4.3).
Labels 0 skin, 1 black, 2 white, 3 brown.
white_tee_jeans face design on the front camera (r2/face_id.npy: col = (x+22)*80, row = (112-z)*80).
Labels 0 skin, 1 black, 2 white, 3 blue. Reads clean.npy if present else materials.npy.
Writes r2/face_cls.npy (-1 = leave), r2/face-design.png, pre.npy.
  * class boundaries smoothed (one-hot Gaussian, sigma 0.2 mm)
  * eyes, Pixar (RULES 4.9): opening = the eye region of the labels (white + iris + texture lash, one component per
    eye); thick black upper lash LASH mm along its top edge; white below; round black iris r = 0.52 x opening height
    at the iris, centred between the lids so it touches both; one white catchlight r = 0.3 x iris r, upper right
    (+x, same side both eyes). Gaze symmetric about the head midline, the art's mean inward offset.
  * teeth: one smooth white crescent fitted to the texture teeth, pinned at the corners; other white/black in the
    mouth window -> skin"""
import os, numpy as np
from scipy import ndimage as ndi
from PIL import Image
X0, Z1, PPM = -26, 126, 80
ids = np.load('r2/face_id.npy'); H, W = ids.shape
lab3 = np.load('clean.npy' if os.path.exists('clean.npy') else 'materials.npy').astype(int)
rgb = np.load('face_rgb.npy').astype(float)
L = np.where(ids >= 0, lab3[np.clip(ids, 0, None)], -1)
TEX = np.where(ids[..., None] >= 0, rgb[np.clip(ids, 0, None)], 255.)
XX, ZZ = np.meshgrid((np.arange(W) + .5)/PPM + X0, Z1 - (np.arange(H) + .5)/PPM)
def box(x0, x1, z0, z1): return (XX >= x0) & (XX <= x1) & (ZZ >= z0) & (ZZ <= z1)
K = 5; Lb = np.where(L >= 0, L, 4)
P = np.stack([ndi.gaussian_filter((Lb == k).astype('f4'), 0.20*PPM) for k in range(K)])
cls = P.argmax(0); cls[(L < 0) | (cls == 4)] = -1; del P
LASH, IRIS_K, CATCH_K = 0.50, 0.52, 0.30
EYEBOX = {'R': (-15.5, -3.5, 103.5, 111.6), 'L': (2.0, 16.5, 105.5, 114.3)}
lum = TEX.mean(2)
eyes = {}
for nm, bx in EYEBOX.items():
    sel = box(*bx)
    dark = sel & (lum < 90) & np.isin(L, [1, 2])                 # brown/black iris in the texture
    lbl, nlab = ndi.label(dark); big = np.argmax(np.bincount(lbl.ravel())[1:]) + 1
    ix_tex = XX[lbl == big].mean()
    nonskin = sel & np.isin(L, [1, 2])
    lb2, _ = ndi.label(nonskin); O = lb2 == np.bincount(lb2[lbl == big]).argmax()
    O = ndi.binary_fill_holes(O)
    # kurta_boy: the texture opening edge is serrated (painted lash spikes): open with a 0.2 mm disk (spikes out),
    # then smooth the upper / lower outline per column (sigma OUT_SIG mm) and rebuild the almond from them
    dk = np.hypot(*np.mgrid[-16:17, -16:17]) <= 16
    O = ndi.binary_opening(np.pad(O, 20), structure=dk)[20:-20, 20:-20]
    lb3, _ = ndi.label(O); O = lb3 == np.argmax(np.bincount(lb3.ravel())[1:]) + 1
    cols = np.where(O.any(0))[0]
    top = np.full(W, np.nan); bot = np.full(W, np.nan)
    for c_ in cols:
        r_ = np.where(O[:, c_])[0]; top[c_] = ZZ[r_[0], c_]; bot[c_] = ZZ[r_[-1], c_]
    OUT_SIG = 0.30
    top[cols] = ndi.gaussian_filter1d(top[cols], OUT_SIG*PPM, mode='nearest')
    bot[cols] = ndi.gaussian_filter1d(bot[cols], OUT_SIG*PPM, mode='nearest')
    ok3 = top[cols] - bot[cols] > 0.05; cols = cols[ok3]; top2 = np.full(W, np.nan); bot2 = np.full(W, np.nan)
    top2[cols] = top[cols]; bot2[cols] = bot[cols]; top, bot = top2, bot2
    O = (ZZ <= np.nan_to_num(top, nan=-1e9)[None, :]) & (ZZ >= np.nan_to_num(bot, nan=1e9)[None, :])
    eyes[nm] = dict(O=O, top=top, bot=bot, ix_tex=ix_tex, x0=XX[0, cols[0]], x1=XX[0, cols[-1]])
    print('eye %s: opening x %.2f..%.2f, z %.2f..%.2f, texture iris x %.2f' % (nm, eyes[nm]['x0'], eyes[nm]['x1'],
          np.nanmin(bot), np.nanmax(top), ix_tex))
# white part (below the lash) per eye: its own x extent defines the eye centre (the lash flick is outside it)
for nm, e in eyes.items():
    h = e['top'] - e['bot'] - LASH
    good = np.where(h > 0.6)[0]; e['wx0'], e['wx1'] = XX[0, good[0]], XX[0, good[-1]]; e['wc'] = 0.5*(e['wx0'] + e['wx1'])
MID = 0.5*(eyes['R']['wc'] + eyes['L']['wc'])
inward = np.mean([abs(eyes[n]['wc'] - MID) - abs(eyes[n]['ix_tex'] - MID) for n in eyes])
half = np.mean([abs(eyes[n]['wc'] - MID) for n in eyes]) - inward
print('head midline x %.2f, eye centres %.2f / %.2f, art inward gaze %.2f mm -> irises at x = midline -/+ %.2f' % (
      MID, eyes['R']['wc'], eyes['L']['wc'], inward, half))
for nm, e in eyes.items():
    O, top, bot = e['O'], e['top'], e['bot']
    ix = MID + half*(-1 if nm == 'R' else 1); ci = int(round((ix - X0)*PPM - .5))
    hgt = (top[ci] - LASH) - bot[ci]; R = IRIS_K*hgt; iz = 0.5*((top[ci] - LASH) + bot[ci])
    topm = np.where(np.isnan(top), -1e9, top)[None, :]
    sgn_in = 1 if nm == 'R' else -1                      # inner (nose) corner: +x end for R, -x end for L
    s_in = np.clip(((e['wx1'] - XX) if nm == 'R' else (XX - e['wx0']))/(e['wx1'] - e['wx0']), 0, None)
    t = LASH*np.clip(s_in/0.22, 0, 1)**0.6               # full LASH over the outer 78 %, tapering to 0 at the inner corner
    tv = np.where(np.isnan(top), np.nan, top); ok_ = ~np.isnan(tv)
    ts = tv.copy(); ts[ok_] = ndi.gaussian_filter1d(tv[ok_], 0.3*PPM, mode='nearest')
    slope = np.zeros(W); slope[ok_] = np.gradient(ts[ok_])*PPM          # dz/dx of the upper lid
    vert = np.minimum(np.sqrt(1 + slope**2), 2.5)[None, :]             # vertical band = perpendicular t x sec(angle)
    lash = O & (ZZ > topm - t*vert) & (t >= 0.25)        # no hairline (< 0.25 mm) toward the inner corner
    hw = np.nan_to_num(top - bot - LASH, nan=0)[None, :] < 0.5
    lash |= O & ~lash & np.broadcast_to(hw, O.shape) & (s_in > 0.5)     # outer flick: all lash; inner tip stays white
    white = O & ~lash
    iris = white & ((XX - ix)**2 + (ZZ - iz)**2 < R**2)
    cr = CATCH_K*R; cx, cz = ix + 0.42*R, iz + 0.42*R
    catch = iris & ((XX - cx)**2 + (ZZ - cz)**2 < cr**2)
    ring = box(*EYEBOX[nm]) & ~O & np.isin(cls, [1, 2]) & (ndi.distance_transform_edt(~O)/PPM < 0.5) & (ZZ < np.nanmax(top) - 0.3)
    cls[ring] = 0
    cls[white] = 2; cls[iris] = 1; cls[catch] = 2; cls[lash] = 1
    print('eye %s: iris (%.2f, %.2f) r %.2f (opening %.2f mm), catchlight r %.2f; white %.2f, iris %.2f, lash %.2f mm2' % (
        nm, ix, iz, R, hgt, cr, (white & ~iris).sum()/PPM**2, (iris & ~catch).sum()/PPM**2, lash.sum()/PPM**2))
# mouth: closed smile, no teeth in the sculpt (intake: closed) -> any white/black in the mouth window -> skin
MB = box(-10.0, 9.0, 92.0, 99.5)
mouth_clear = MB & np.isin(cls, [1, 2]); cls[mouth_clear] = 0
print('mouth: %.2f mm2 white/black -> skin (lips skin, no line)' % (mouth_clear.sum()/PPM**2))
# round 2 (owner circles: brow tips skin "visible from upside downside"): the brows are raised pads and the texture
# brow ends short of the pad at the inner tips. Pad = height above a grey opening (disk r 2 mm) of the front depth
# map > PAD_MIN, connected to the brow black, plus its steep rim (slope > RIM_GRAD); union smoothed -> black.
PAD_MIN, PAD_REACH, RIM_GRAD = 0.30, 1.0, 1.5      # renders/pad_tips.png: pads 0.35-0.5 mm, the skin between the brows ~0.25
_z = np.load('printable.npz'); _cy = _z['v'][_z['f']][:, :, 1].mean(1); del _z
Hd = np.where(ids >= 0, -_cy[np.clip(ids, 0, None)], np.nan); Hd = np.nan_to_num(Hd, nan=np.nanmin(Hd))
sm4 = Hd[::4, ::4]; fp = np.hypot(*np.mgrid[-40:41, -40:41]) <= 40
res = np.repeat(np.repeat(sm4 - ndi.grey_opening(sm4, footprint=fp), 4, 0), 4, 1)[:H, :W]
gz, gx = np.gradient(ndi.gaussian_filter(Hd, 2)); grad = np.hypot(gx, gz)*PPM
for bx in [(-18.0, -3.0, 111.4, 118.5), (0.5, 16.5, 114.0, 120.5)]:
    wb = box(*bx); blk = wb & (cls == 1)
    reach = ndi.distance_transform_edt(~blk)/PPM < PAD_REACH
    pad = wb & reach & (res > PAD_MIN)
    lbp, _ = ndi.label(pad | ndi.binary_dilation(blk, iterations=2)); pad &= np.isin(lbp, np.unique(lbp[blk]))
    rim = wb & reach & (grad > RIM_GRAD) & ndi.binary_dilation(pad, iterations=int(0.12*PPM))
    shape = ndi.gaussian_filter((blk | pad | rim).astype('f4'), 0.06*PPM) > 0.5
    add = shape & wb & (cls == 0) & reach
    cls[add] = 1
    # round 2b: sculpted strand ends sticking out under the pad's lower inner corner (fixtures r2-brow-*-tip failed with
    # 0.09-0.14 mm2 skin): close the brow shape (disk CLOSE_MM) on raised pixels only (res > CLOSE_RES)
    blk2 = wb & (cls == 1); dk = np.hypot(*np.mgrid[-28:29, -28:29]) <= 28            # 0.35 mm at 80 px/mm
    clo = ndi.binary_closing(np.pad(blk2, 30), structure=dk)[30:-30, 30:-30]
    add2 = clo & wb & (cls == 0) & (res > 0.15); cls[add2] = 1
    print('brow pad %s: %.2f mm2 skin -> black (+ %.2f mm2 closing)' % ('R' if bx[0] < 0 else 'L', add.sum()/PPM**2, add2.sum()/PPM**2))
np.save('r2/face_cls.npy', cls.astype('i1'))
PAL = np.array([[222, 164, 133], [14, 14, 16], [245, 245, 240], [76, 44, 33], [255, 255, 255]], "u1")
Image.fromarray(PAL[np.where(cls >= 0, cls, 4)]).save('r2/face-design.png')
ok = (ids >= 0) & (cls >= 0); n = len(lab3)
cnt = np.zeros((n, 4)); np.add.at(cnt, (ids[ok], cls[ok]), 1)
zz_ = np.load('printable.npz'); T = zz_['v'][zz_['f']]; Nf = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
front = Nf[:, 1] < -0.25*np.linalg.norm(Nf, axis=1)
seen = (cnt.sum(1) > 0) & front; pre = lab3.copy(); pre[seen] = cnt[seen].argmax(1)
np.save('pre.npy', pre.astype('u1')); print('pre.npy: %d faces voted, %d changed' % (seen.sum(), (pre != lab3).sum()))
