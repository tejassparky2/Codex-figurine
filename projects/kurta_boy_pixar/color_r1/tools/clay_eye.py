"""kurta_boy_pixar: Pixar eyes re-traced on the CLAY (owner: art decides the colour, clay decides every edge).
Runs after design_fig.py (reads r2/face_cls.npy, r2/face_id.npy, printable.npz, pre.npy's source materials.npy).
The sculpt (T0 sheet): eyeball with a recessed iris dish + pupil dome, an upper lid rim, a row of lash beads on it.
  * opening (white almond) = eyeball region on the front camera: |grad(residual to a fitted eye sphere)| < G_MAX,
    inside the texture opening, opened 0.2 mm, outline smoothed per column (sigma 0.3 mm)
  * iris = circle fitted (least squares) to the sculpted dish outline (residual < DISH), away from the lids;
    clipped by the opening; one white catchlight r 0.3 x iris at (+0.42R, +0.42R) = upper right as in the art
  * upper lash = the lid rim + the bead row: from the opening's top edge up to a smooth envelope over the bead tops
    (max filter 0.7 mm of the texture opening's top edge, gaussian 0.35 mm, +0.05 mm); < 0.25 mm thick -> skin
  * everything else in the eye box that was white/black -> skin (no lower line)
Writes r2/face_cls.npy (in place, keeps r2/face_cls_design.npy), pre.npy, r2/clay_eye.json"""
import json, numpy as np
from scipy import ndimage as ndi
X0, Z1, PPM = -26, 126, 80
G_MAX, DISH, CATCH_K, MIN_LASH, LASH_CAP = 1.0, -0.08, 0.30, 0.25, 0.95
BEAD_R, BEAD_REL, BEAD_BAND = 0.30, 0.06, 1.6
ids = np.load('r2/face_id.npy'); H, W = ids.shape
cls = np.load('r2/face_cls.npy'); np.save('r2/face_cls_design.npy', cls)
z = np.load('printable.npz'); V, F = z['v'], z['f']
XX, ZZ = np.meshgrid((np.arange(W) + .5)/PPM + X0, Z1 - (np.arange(H) + .5)/PPM)
BOX = {'R': (-15.5, -2.5, 103.0, 112.0), 'L': (1.5, 16.5, 105.0, 114.6)}   # stops under the brows
rep = {}
for nm, (x0, x1, z0, z1) in BOX.items():
    c0, c1 = int((x0 - X0)*PPM), int((x1 - X0)*PPM); r0, r1 = int((Z1 - z1)*PPM), int((Z1 - z0)*PPM)
    sl = (slice(r0, r1), slice(c0, c1)); idc = ids[sl]; x, zz = XX[sl], ZZ[sl]
    t = V[F[np.clip(idc, 0, None)]]; a, b, c = t[..., 0, :], t[..., 1, :], t[..., 2, :]
    n = np.cross(b - a, c - a); ny = np.where(np.abs(n[..., 1]) < 1e-9, 1e-9, n[..., 1])
    y = np.where(idc >= 0, a[..., 1] - (n[..., 0]*(x - a[..., 0]) + n[..., 2]*(zz - a[..., 2]))/ny, np.nan); del t, a, b, c, n
    cl = cls[sl]
    O = np.isin(cl, [1, 2]); lb, _ = ndi.label(O); sz = np.bincount(lb.ravel()); sz[0] = 0; O = ndi.binary_fill_holes(lb == sz.argmax())
    core = ndi.binary_erosion(O, iterations=int(0.5*PPM)) & np.isfinite(y)
    Q = np.stack([x, y, zz], -1); use = core.copy()
    for it in range(6):                                  # robust sphere: the iris dish and lids drop out
        P = Q[use]; A = np.c_[2*P, np.ones(len(P))]; s = np.linalg.lstsq(A, (P**2).sum(1), rcond=None)[0]
        cen = s[:3]; R = np.sqrt(s[3] + (cen**2).sum()); res = np.linalg.norm(Q - cen, axis=-1) - R
        use = core & (np.abs(res) < max(0.04, 2.5*np.sqrt(np.nanmean(res[use]**2))))
    r = ndi.gaussian_filter(np.nan_to_num(res, nan=5), 0.05*PPM); gz, gx = np.gradient(r); G = np.hypot(gx, gz)*PPM
    cand = (G < G_MAX) & ndi.binary_dilation(O, iterations=4)
    lb2, _ = ndi.label(cand); k = np.bincount(lb2[ndi.binary_erosion(O, iterations=int(0.6*PPM))]); k[0] = 0
    op = ndi.binary_fill_holes(lb2 == k.argmax())
    dk = np.hypot(*np.mgrid[-16:17, -16:17]) <= 16; op = ndi.binary_opening(np.pad(op, 20), structure=dk)[20:-20, 20:-20]
    lb3, _ = ndi.label(op); s3 = np.bincount(lb3.ravel()); s3[0] = 0; op = lb3 == s3.argmax()
    # smooth outline per column
    Wc = op.shape[1]; cols = np.where(op.any(0))[0]
    top = np.array([zz[np.where(op[:, j])[0][0], j] for j in cols]); bot = np.array([zz[np.where(op[:, j])[0][-1], j] for j in cols])
    top = ndi.gaussian_filter1d(top, 0.3*PPM, mode='nearest'); bot = ndi.gaussian_filter1d(bot, 0.3*PPM, mode='nearest')
    keep = top - bot > 0.05; cols, top, bot = cols[keep], top[keep], bot[keep]
    T = np.full(Wc, np.nan); B = np.full(Wc, np.nan); T[cols] = top; B[cols] = bot
    open_ = (zz <= np.nan_to_num(T, nan=-1e9)[None]) & (zz >= np.nan_to_num(B, nan=1e9)[None])
    # iris: sculpted dish
    dish = open_ & (res < DISH); lb4, _ = ndi.label(dish); s4 = np.bincount(lb4.ravel()); s4[0] = 0
    dish = ndi.binary_fill_holes(lb4 == s4.argmax())
    edge = dish ^ ndi.binary_erosion(dish); far = ndi.distance_transform_edt(open_)/PPM > 0.25
    px, pz = x[edge & far], zz[edge & far]
    A = np.c_[2*px, 2*pz, np.ones(len(px))]; s = np.linalg.lstsq(A, px**2 + pz**2, rcond=None)[0]
    ix, iz = s[0], s[1]; ir_dish = np.sqrt(s[2] + ix**2 + iz**2)
    fit_rms = np.sqrt(np.mean((np.hypot(px - ix, pz - iz) - ir_dish)**2))
    # the iris EDGE is the sculpted ring = the residual ridge round the dish (dish contour is only the bowl's inside):
    # rays from the dish centre within +-55 deg of horizontal, argmax of the residual inside the opening (1.6-3.3 mm)
    rs = ndi.gaussian_filter(np.nan_to_num(res, nan=-9), 0.04*PPM); opi = ndi.binary_erosion(open_, iterations=8)
    radii = []
    for ang in np.r_[np.linspace(-55, 55, 23), np.linspace(125, 235, 23)]:
        rr = np.arange(1.6, 3.3, 1/PPM); cx_ = (ix + rr*np.cos(np.radians(ang)) - x[0, 0])*PPM; cz_ = (zz[0, 0] - (iz + rr*np.sin(np.radians(ang))))*PPM
        ci, ri = np.round(cx_).astype(int), np.round(cz_).astype(int)
        okr = (ci >= 0) & (ci < op.shape[1]) & (ri >= 0) & (ri < op.shape[0])
        if not okr.all() or not opi[ri, ci].all(): continue
        v = rs[ri, ci]; j = int(np.argmax(v))
        if 0 < j < len(v) - 1: radii.append(rr[j])
    ir = float(np.median(radii)) if len(radii) >= 6 else ir_dish
    iris = open_ & ((x - ix)**2 + (zz - iz)**2 < ir**2)
    cr = CATCH_K*ir; catch = iris & ((x - (ix + 0.42*ir))**2 + (zz - (iz + 0.42*ir))**2 < cr**2)
    # lash: lid rim + bead row, smooth envelope over the texture opening's top edge (bead tops)
    ocols = np.where(O.any(0))[0]
    otop = np.full(Wc, np.nan); obot = np.full(Wc, np.nan)
    otop[ocols] = [zz[np.where(O[:, j])[0][0], j] for j in ocols]; obot[ocols] = [zz[np.where(O[:, j])[0][-1], j] for j in ocols]
    env = otop.copy(); env[ocols] = ndi.maximum_filter1d(otop[ocols], int(0.7*PPM), mode='nearest')
    env[ocols] = ndi.gaussian_filter1d(env[ocols], 0.35*PPM, mode='nearest') + 0.05
    lb_ = np.where(np.isnan(T), obot, T)                  # lash bottom: opening top, or the texture tail beyond the corners
    thick = np.nan_to_num(env - lb_, nan=0); env_raw = env.copy()
    # inner (nose) corner taper, as design_fig: full lash over the outer 85 %, down to 0 at the inner corner, and a cap
    # of LASH_CAP so the rim down the inner corner does not turn into a lower line
    xc = x[0]; xa, xb = xc[cols[0]], xc[cols[-1]]
    s_in = np.clip(((xb - xc) if nm == 'R' else (xc - xa))/(xb - xa), 0, None)
    cap = LASH_CAP*np.clip(s_in/0.15, 0, 1)**0.6
    thick = np.minimum(thick, cap); env = np.where(np.isnan(lb_), env, lb_ + thick)
    lash = (zz <= np.nan_to_num(env, nan=-1e9)[None]) & (zz > np.nan_to_num(lb_, nan=1e9)[None]) & ndi.binary_dilation(O, iterations=int(0.25*PPM))
    lash &= (thick >= MIN_LASH)[None]
    lash &= ~open_
    # sculpted lash BEADS (C2b: sculpted lashes -> black = the clay relief): narrow peaks on the lid round the opening
    # (relief = height - grey opening with a BEAD_R disk, at 40 px/mm), within BEAD_BAND mm of the opening, above its
    # lower edge level; closed 0.12 mm and added to the lash, so the beads round the outer corner are black too
    h = -np.nan_to_num(y, nan=np.nanmax(y)); h2 = h[::2, ::2]; rr_ = int(BEAD_R*PPM/2)
    fp = np.hypot(*np.mgrid[-rr_:rr_ + 1, -rr_:rr_ + 1]) <= rr_
    rel = np.repeat(np.repeat(h2 - ndi.grey_opening(h2, footprint=fp), 2, 0), 2, 1)[:h.shape[0], :h.shape[1]]
    dist_o = ndi.distance_transform_edt(~open_)/PPM
    inr = (x[0] >= x[0][cols[0]]) & (x[0] <= x[0][cols[-1]])
    above = zz > (np.interp(x[0], x[0][cols], B[cols]) + np.where(inr, 0.3, -0.4))[None]   # not the lower lid; corner tips in
    beads = (rel > BEAD_REL) & (dist_o < BEAD_BAND) & ~open_ & above & ~(zz > np.nan_to_num(env_raw, nan=1e9)[None] + 1.0)
    beads = ndi.binary_closing(np.pad(beads, 12), structure=np.hypot(*np.mgrid[-10:11, -10:11]) <= 10)[12:-12, 12:-12]
    lbb, nb = ndi.label(beads); keepb = np.zeros(nb + 1, bool)
    for j in np.unique(lbb[ndi.binary_dilation(lash, iterations=3)]): keepb[j] = j > 0   # only bead groups touching the lash
    beads = keepb[lbb]
    beads &= (s_in >= 0.12)[None]                         # no bead line down the inner (nose) corner
    lash |= beads & ~open_
    old = cl.copy()
    near = ndi.binary_dilation(O, iterations=int(0.4*PPM)) & (cl >= 0)
    cl[near & np.isin(cl, [1, 2])] = 0
    cl[open_] = 2; cl[iris] = 1; cl[catch] = 2; cl[lash] = 1
    cls[sl] = cl
    dbg = np.stack([np.clip(0.5 + rel*4, 0, 1)]*3, -1); dbg[lash] = dbg[lash]*0.4 + np.array([0, 0, 0.6]); dbg[beads] = [1, 0, 0]; dbg[open_ ^ ndi.binary_erosion(open_)] = [0, 1, 0]
    from PIL import Image as _I; _I.fromarray((dbg*255).astype('u1')).save('r2/beads_%s.png' % nm)
    op_h = np.nanmax(T - B)
    rep[nm] = dict(opening_mm2=round(open_.sum()/PPM**2, 2), opening_h_mm=round(float(op_h), 2), iris=[round(ix, 2), round(iz, 2), round(ir, 2)],
                   iris_over_opening=round(float(ir/op_h), 3), iris_fit_rms=round(float(fit_rms), 3), dish_r=round(float(ir_dish), 2), ring_rays=len(radii), ring_r_iqr=[round(float(q), 2) for q in np.percentile(radii, [25, 75])] if radii else None, catch_r=round(cr, 2),
                   lash_mm2=round(lash.sum()/PPM**2, 2), beads_mm2=round(beads.sum()/PPM**2, 2), lash_thick_p50=round(float(np.nanmedian(thick[thick > 0])), 2),
                   changed_px=int((cl != old).sum()), sphere=[round(float(v), 2) for v in np.r_[cen, R]])
    print(nm, rep[nm])
np.save('r2/face_cls.npy', cls.astype('i1')); json.dump(rep, open('r2/clay_eye.json', 'w'), indent=1)
from PIL import Image
PAL = np.array([[222, 164, 133], [14, 14, 16], [245, 245, 240], [76, 44, 33], [255, 255, 255]], 'u1')
Image.fromarray(PAL[np.where(cls >= 0, cls, 4)]).save('r2/face-design.png')
lab3 = np.load('materials.npy').astype(int); ok = (ids >= 0) & (cls >= 0); nF = len(lab3)
cnt = np.zeros((nF, 4)); np.add.at(cnt, (ids[ok], cls[ok]), 1)
Tt = V[F]; Nf = np.cross(Tt[:, 1] - Tt[:, 0], Tt[:, 2] - Tt[:, 0]); front = Nf[:, 1] < -0.25*np.linalg.norm(Nf, axis=1)
seen = (cnt.sum(1) > 0) & front; pre = lab3.copy(); pre[seen] = cnt[seen].argmax(1)
# hidden walls (bead sides, lid rim seen from the side / above): faces in the eye boxes that the front camera does not
# vote, at most HID_DEPTH mm behind the visible surface at their projected pixel, take the design class there when it
# is lash black (one bead = one colour), and lose texture black/white where the design says skin (stray wings)
HID_DEPTH = 1.0
C = Tt.mean(1); col = np.floor((C[:, 0] - X0)*PPM).astype(int); row = np.floor((Z1 - C[:, 2])*PPM).astype(int)
inwin = (col >= 0) & (col < W) & (row >= 0) & (row < H)
inbox = np.zeros(len(C), bool)
for nm, (x0, x1, z0, z1) in BOX.items():
    inbox |= (C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 2] > z0) & (C[:, 2] < z1) & (C[:, 1] < -10)
cand = inbox & inwin & ~seen
ci, ri = col[cand], row[cand]; vid = ids[ri, ci]; dc = cls[ri, ci]
okv = vid >= 0
depth = np.where(okv, C[cand, 1] - C[np.clip(vid, 0, None), 1], 9)
near_ = okv & (depth < HID_DEPTH) & (depth > -0.3)
fidx = np.flatnonzero(cand)
to_blk = fidx[near_ & (dc == 1) & (pre[fidx] != 1)]
to_skin = fidx[near_ & (dc == 0) & np.isin(pre[fidx], [1, 2])]
pre[to_blk] = 1; pre[to_skin] = 0
ar = 0.5*np.linalg.norm(Nf, axis=1)
print('hidden walls: %.2f mm2 -> lash black, %.2f mm2 texture black/white -> skin' % (ar[to_blk].sum(), ar[to_skin].sum()))
np.save('pre.npy', pre.astype('u1')); print('pre.npy: %d faces voted, %d changed vs materials' % (seen.sum(), (pre != lab3).sum()))
