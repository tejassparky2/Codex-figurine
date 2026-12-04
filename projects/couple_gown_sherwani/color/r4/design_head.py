"""Couple round 4 face design on a head-frame camera (r4/headcam.py), the white_tee_jeans method.
usage: design_head.py NAME   (params in r4/design.json[NAME]) -> r4/NAME/cls.npy, design.png, design_grid.png
Labels 0 skin, 1 black, 2 white, 3 gold, 4 purple.
  * every class boundary in the window smoothed (one-hot Gaussian SMOOTH mm): hairline, brows, collar
  * beard (groom): one SOLID shape: texture-dark + black labels in the beard box, closed (CLOSE mm), chin holes filled
    with the lips counted as solid, lips removed, edge smoothed (BEARD_SMOOTH mm); stubble dots outside it -> skin.
    Owner 2026-12-04 circled the skin patches between moustache and jaw beard: "art has hair here but model don't"
  * eyes, Pixar (RULES 4.9): opening = black/white label component holding the texture iris; thick upper lash; iris
    r = 0.52 x opening height, between the lids; ONE catchlight r = 0.3 x iris at (CATCH_SIDE*0.42R, +0.42R).
    Owner 2026-12-04: "both pupil white dot should be looking same side as art" (art: upper LEFT, both eyes).
    Gaze = the art: both irises keep the mean texture offset from their eye centres
  * teeth (bride): one crescent, deg-4 fit pinned at the corners; other white in the mouth box -> skin"""
import sys, json, numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
NAME = sys.argv[1]; P = json.load(open('r4/design.json'))[NAME]; d = 'r4/%s/' % NAME
FR = json.load(open(d + 'frame.json')); X0, X1, Z0, Z1 = FR['win']; PPM = FR['ppm']
ids = np.load(d + 'ids.npy'); H, W = ids.shape; labp = np.load(d + 'labp.npy').astype(int)
L = np.where(ids >= 0, labp[np.clip(ids, 0, None)], -1)
TEX = np.array(Image.open(d + 'tex.png')).astype(float); lum = TEX.mean(2)
XX, ZZ = np.meshgrid((np.arange(W) + .5)/PPM + X0, Z1 - (np.arange(H) + .5)/PPM)


def box(b):
    x0, x1, z0, z1 = b
    return (XX >= x0) & (XX <= x1) & (ZZ >= z0) & (ZZ <= z1)


def disk(mm):
    r = max(1, int(round(mm*PPM)))
    return np.hypot(*np.mgrid[-r:r+1, -r:r+1]) <= r


def close(m, mm, f=4):
    """binary closing at PPM/f (a 1.2 mm disk at 80 px/mm is too slow), result back at full size, edge re-smoothed"""
    sm = ndi.zoom(m.astype('f4'), 1/f, order=1) > 0.5
    r = max(1, int(round(mm*PPM/f)))
    k = np.hypot(*np.mgrid[-r:r+1, -r:r+1]) <= r
    c = ndi.binary_closing(np.pad(sm, r + 2), structure=k)[r+2:-r-2, r+2:-r-2]
    up = ndi.zoom(c.astype('f4'), (m.shape[0]/c.shape[0], m.shape[1]/c.shape[1]), order=1) > 0.5
    return up | m


def smooth(m, mm):
    return ndi.gaussian_filter(m.astype('f4'), mm*PPM) > 0.5


K = 6
Lb = np.where(L >= 0, L, 5)
S = P.get('smooth', 0.25)
Pr = np.stack([ndi.gaussian_filter((Lb == k).astype('f4'), S*PPM) for k in range(K)])
cls = Pr.argmax(0)
cls[(L < 0) | (cls == 5)] = -1
del Pr
rep = []
if 'beard_box' in P:
    bb = box(P['beard_box']) & (L >= 0)
    gb = TEX[..., 1] - TEX[..., 2]                         # lips are pink (G-B < ~45); lit chin skin is orange
    lips = bb & box(P['mouth_box']) & (lum > P.get('lip_lum', 95)) & (gb < P.get('lip_gb', 45))
    if 'lip_arc' in P:                  # lower lip edge designed: a parabola through the corners and the centre
        ax, az = np.array(P['lip_arc'], float).T
        q = np.polyfit(ax, az, 2)
        lips = bb & box(P['mouth_box']) & (ZZ > np.polyval(q, XX)) & (lum > P.get('lip_lum', 105))
    if 'lip_top_arc' in P:              # whole mouth designed (RULES 4.3: lips skin, no line in the mouth): two arcs
        tx, tz = np.array(P['lip_top_arc'], float).T
        qt = np.polyfit(tx, tz, 2)
        lips = bb & box(P['mouth_box']) & (ZZ > np.polyval(q, XX)) & (ZZ < np.polyval(qt, XX))
    lb, _ = ndi.label(lips)
    x, z = P['lip_seed']
    seed = lb[int((Z1-z)*PPM), int((x-X0)*PPM)]
    lips = smooth(lb == seed, 0.15) if seed else np.zeros_like(lips)
    dark = bb & ((lum < P.get('beard_lum', 110)) | (L == 1)) & ~lips
    solid = close(dark, P.get('close', 1.2)) | lips
    solid = ndi.binary_fill_holes(solid) & bb
    beard = smooth((solid & ~lips) | ((cls == 1) & ~bb), P.get('beard_smooth', 0.35)) & ~lips & bb
    old = (cls == 1) & bb
    if 'beard_add_box' in P:          # new black only on the lower face (no box-edge blocks by the ears)
        beard &= old | box(P['beard_add_box'])
        beard = smooth(beard, 0.15) & ~lips & bb
    cls[bb & beard] = 1
    cls[bb & ~beard & (cls == 1)] = 0
    np.save(d + 'beard.npy', beard)
    rep.append('beard %.1f mm2 (was %.1f), lips %.1f mm2 kept skin' % (beard.sum()/PPM**2, old.sum()/PPM**2, lips.sum()/PPM**2))
for b in P.get('brows', []):            # brows: re-smooth the black pad edge harder (owner: "looks so jagged")
    bx = box(b) & (cls >= 0)
    blk = smooth(cls == 1, P.get('brow_smooth', 0.45))     # smoothed on the whole image: no box-edge cut
    cls[bx & blk] = 1; cls[bx & ~blk & (cls == 1)] = 0
LASH, IRIS_K, CATCH_K, CS = 0.45, 0.52, 0.30, P.get('catch_side', -1)
eyes = {}
for nm, b in P['eyes'].items():
    sel = box(b)
    dk = sel & (lum < 90) & np.isin(L, [1, 2])
    lbl, _ = ndi.label(dk)
    big = np.argmax(np.bincount(lbl.ravel())[1:]) + 1
    ns = sel & np.isin(L, [1, 2])
    if P.get('eye_from_tex'):           # opening traced on the texture: bright sclera + the dark iris, not the lash wings
        sat = TEX.max(2) - TEX.min(2)
        ns = sel & (((lum > P.get('sclera_lum', 160)) & (sat < 70)) | (lbl == big))
        ns = close(ns, 0.3, f=1) & sel
    if P.get('eye_ellipse'):            # keep the opening near its iris (no white wings at the outer corners)
        ea, eb_ = P['eye_ellipse']; icx, icz = XX[lbl == big].mean(), ZZ[lbl == big].mean()
        ns &= ((XX - icx)/ea)**2 + ((ZZ - icz)/eb_)**2 < 1
    lb2, _ = ndi.label(ns)
    O = lb2 == np.bincount(lb2[lbl == big]).argmax()
    O = ndi.binary_fill_holes(O)
    if P.get('eye_open'):               # spiky texture lashes off the opening (bride r3: "lashes were spiky blobs")
        r_ = int(round(P['eye_open']*PPM)); k_ = np.hypot(*np.mgrid[-r_:r_+1, -r_:r_+1]) <= r_
        O = ndi.binary_opening(np.pad(O, r_ + 2), structure=k_)[r_+2:-r_-2, r_+2:-r_-2]
        lb3, _ = ndi.label(O); O = lb3 == np.bincount(lb3[lbl == big]).argmax() if (lb3[lbl == big] > 0).any() else O
    O = smooth(O, P.get('eye_smooth', 0.25)) & sel
    if P.get('lid_smooth'):             # lids as smooth curves: per-column top/bottom, Gaussian along x, O clipped
        cs_ = np.where(O.any(0))[0]
        tp = np.array([ZZ[np.where(O[:, c_])[0][0], c_] for c_ in cs_])
        bt = np.array([ZZ[np.where(O[:, c_])[0][-1], c_] for c_ in cs_])
        sg = P['lid_smooth']*PPM
        tps = np.minimum(tp, ndi.gaussian_filter1d(tp, sg, mode='nearest'))
        bts = np.maximum(bt, ndi.gaussian_filter1d(bt, sg, mode='nearest'))
        T_ = np.full(W, -1e9); B_ = np.full(W, 1e9); T_[cs_] = tps; B_[cs_] = bts
        O &= (ZZ <= T_[None, :]) & (ZZ >= B_[None, :])
        lb4, _ = ndi.label(O); O = lb4 == np.bincount(lb4[O]).argmax()
    cols = np.where(O.any(0))[0]
    top = np.full(W, np.nan); bot = np.full(W, np.nan)
    for c_ in cols:
        r_ = np.where(O[:, c_])[0]
        top[c_] = ZZ[r_[0], c_]; bot[c_] = ZZ[r_[-1], c_]
    h = top - bot - LASH
    good = np.where(np.nan_to_num(h) > 0.6)[0]
    e = dict(O=O, top=top, bot=bot, ix_tex=XX[lbl == big].mean(), wx0=XX[0, good[0]], wx1=XX[0, good[-1]])
    e['wc'] = .5*(e['wx0'] + e['wx1'])
    eyes[nm] = e
off = np.mean([e['ix_tex'] - e['wc'] for e in eyes.values()])
rep.append('gaze: texture irises sit %.2f mm from the eye centres (mean); both irises use it' % off)
for nm, e in eyes.items():
    O, top, bot = e['O'], e['top'], e['bot']
    ix = e['ix_tex'] if P.get('iris_at_tex') else e['wc'] + off
    ci = int(round((ix - X0)*PPM - .5))
    hgt = (top[ci] - LASH) - bot[ci]
    R = IRIS_K*hgt
    iz = .5*((top[ci] - LASH) + bot[ci])
    topm = np.where(np.isnan(top), -1e9, top)[None, :]
    s_in = np.clip(((e['wx1'] - XX) if P['inner'][nm] > 0 else (XX - e['wx0']))/(e['wx1'] - e['wx0']), 0, None)
    t = LASH*np.clip(s_in/0.22, 0, 1)**0.6
    tv = top.copy(); ok_ = ~np.isnan(tv); ts = tv.copy()
    ts[ok_] = ndi.gaussian_filter1d(tv[ok_], 0.3*PPM, mode='nearest')
    slope = np.zeros(W); slope[ok_] = np.gradient(ts[ok_])*PPM
    vert = np.minimum(np.sqrt(1 + slope**2), 2.5)[None, :]
    lash = O & (ZZ > topm - t*vert) & (t >= 0.25)
    hw = np.nan_to_num(top - bot - LASH, nan=0)[None, :] < 0.5
    lash |= O & ~lash & np.broadcast_to(hw, O.shape) & (s_in > 0.5)
    white = O & ~lash
    iris = white & ((XX - ix)**2 + (ZZ - iz)**2 < R**2)
    cr = CATCH_K*R
    cx, cz = ix + CS*0.42*R, iz + 0.42*R
    catch = iris & ((XX - cx)**2 + (ZZ - cz)**2 < cr**2)
    eb = box(P['eyes'][nm])
    ring = eb & ~O & np.isin(cls, [1, 2]) & (ndi.distance_transform_edt(~O)/PPM < 0.5) & (ZZ < np.nanmax(top) - 0.3)
    cls[ring] = 0
    cls[eb & ~O & (cls == 2)] = 0
    if P.get('eye_from_tex'):           # black around the opening: thin spikes off, edge rounded
        r_ = int(round(0.22*PPM)); k_ = np.hypot(*np.mgrid[-r_:r_+1, -r_:r_+1]) <= r_
        bo = eb & ~O & (cls == 1)
        keep = ndi.binary_opening(np.pad(bo, r_ + 2), structure=k_)[r_+2:-r_-2, r_+2:-r_-2]
        cls[bo & ~keep] = 0
        bo2 = smooth(eb & ~O & (cls == 1) | (O & (ZZ > topm - LASH)), 0.2) & eb & ~(O & (ZZ <= topm - LASH))
        cls[eb & ~O & (cls == 1) & ~bo2] = 0; cls[bo2 & ~O] = 1
    cls[white] = 2; cls[iris] = 1; cls[catch] = 2; cls[lash] = 1
    rep.append('eye %s: iris (%.2f, %.2f) r %.2f, opening %.2f mm, catchlight r %.2f at %s' % (
        nm, ix, iz, R, hgt, cr, 'upper left' if CS < 0 else 'upper right'))
if 'teeth_box' in P:
    MB = box(P['teeth_box'])
    tw = MB & (L == 2)
    lbt, _ = ndi.label(tw)
    tw = lbt == np.argmax(np.bincount(lbt.ravel())[1:]) + 1
    cols = np.where(tw.any(0))[0]; xs = XX[0, cols]
    tu = np.array([ZZ[np.where(tw[:, c_])[0][0], c_] for c_ in cols])
    tl = np.array([ZZ[np.where(tw[:, c_])[0][-1], c_] for c_ in cols])
    xa, xb = xs[0], xs[-1]
    za, zb = .5*(tu[0] + tl[0]), .5*(tu[-1] + tl[-1])

    def fit(zs):
        w = np.ones(len(xs) + 2); w[-2:] = 200
        return np.polyfit(np.r_[xs, xa, xb], np.r_[zs, za, zb], 4, w=w)
    cu, cl = fit(tu), fit(tl)
    teeth = (XX > xa) & (XX < xb) & (ZZ < np.polyval(cu, XX)) & (ZZ > np.polyval(cl, XX)) & (L >= 0)
    clr = MB & (cls == 2) & ~teeth
    cls[clr] = 0; cls[teeth] = 2
    rep.append('teeth crescent %.2f mm2 (texture %.2f), %.2f mm2 stray white -> skin' % (
        teeth.sum()/PPM**2, tw.sum()/PPM**2, clr.sum()/PPM**2))
# specks: components under SPECK mm2 of any class take the class around them (no stray dots, no slivers)
SPECK = P.get('speck', 0.2)
for k in range(5):
    lb, n = ndi.label(cls == k)
    if n == 0:
        continue
    sz = np.bincount(lb.ravel())
    small = np.isin(lb, np.where(sz < SPECK*PPM**2)[0][1:]) & (lb > 0)
    if small.any():
        idx = ndi.distance_transform_edt(small | (cls < 0), return_distances=False, return_indices=True)
        cls[small] = cls[tuple(idx)][small]
        rep.append('specks: %d px of class %d merged' % (small.sum(), k))
np.save(d + 'cls.npy', cls.astype('i1'))
PAL = np.array([[230, 186, 168], [14, 14, 16], [250, 250, 250], [255, 204, 51], [133, 76, 131], [255, 255, 255]], 'u1')
im = Image.fromarray(PAL[np.where(cls >= 0, cls, 5)])
im.save(d + 'design.png')
s = 20/PPM
g = im.resize((int(W*s), int(H*s)))
dr = ImageDraw.Draw(g)
for x in range(int(np.ceil(X0)), int(X1)+1):
    if x % 5 == 0:
        px = (x-X0)*20; dr.line([(px, 0), (px, g.height)], fill=(255, 0, 0)); dr.text((px+2, 2), str(x), fill='blue')
for zz in range(int(np.ceil(Z0)), int(Z1)+1):
    if zz % 5 == 0:
        py = (Z1-zz)*20; dr.line([(0, py), (g.width, py)], fill=(255, 0, 0)); dr.text((2, py+2), str(zz), fill='blue')
g.save(d + 'design_grid.png')
print('\n'.join(rep))
