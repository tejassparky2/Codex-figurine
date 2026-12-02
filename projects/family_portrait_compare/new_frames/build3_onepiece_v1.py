"""Build a new, strong, separate pair of glasses for one person of family #00025 (v11-neon printed model).

Why (owner, 2026-12-02): the printed pair broke while the supports were removed (26 h print).  The owner cut both pairs
off the printed figurine and wants new ones, "strong", printed separately and glued on.

The new pair copies the printed pair's outline seen along its own forward axis and its temple arms seen from the side:
  * the spots where the old frame was FUSED to the face are part of the rim (they left black marks the rim must cover);
  * rims widened by WIDEN mm per side (about 1.1 -> 1.3 mm) and at least DEPTH mm deep (was ~1.6, thin edges 0.5);
  * a FLAT front (a plane just in front of the old front) so the pair prints face-down with no supports;
  * contact pads: wherever the face is within PAD_REACH mm behind the rim, the back follows the face (glue seats);
  * temple arms at least T_W mm thick and 2*T_H_ADD mm taller, ending against the hair;
  * everything the head occupies (minus the old glasses) is cut away with CLEAR mm clearance;
  * slivers thinner than about 2*OPEN mm are removed.
Built as a distance-like field on a VX voxel grid (smooth surfaces), meshed with marching cubes.
usage: python build3.py dad|mom

VERSION 3 (owner 2026-12-02, after printing version 2): "frame should not be very wide in front", "make the end
frame wider so I get enough space to glue it", "change print position, the sheet look is getting on it", "make the
specs more like the previous model (r3)".  So: slim rims as traced (+0.05 mm), the ORIGINAL curved front (no flat
front: the front is printed standing up, glossy like r3), strength from depth behind the rim (hidden), and the arms
as SEPARATE pieces glued to a wide joint block behind each end piece.  Writes new3_<name>.npz (front, armL, armR).
"""
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage, sparse

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(H))
import raycam  # noqa: E402

WIDEN, DEPTH, PAD_REACH, PAD_SINK, CLEAR, CLOSE = 0.0, 2.0, 1.0, 0.4, 0.12, 0.8
STUB, J_H_ADD, J_W_ADD, FLARE, GAPJ = 2.0, 0.5, 0.8, 1.5, 0.10   # joint block: 2 mm behind the frame, 0.5 mm taller
# and 0.8 mm thicker (inward) than the arm; the arm's first 1.5 mm has the same section; 0.1 mm cut between them
MARK_PAD = 0.3      # the rim is carried over each joint mark (marks.py) with this margin, then the outline smoothed
T_W, T_H_ADD, T_OVERLAP = 1.7, 0.1, 0.8
T_SINK = 0.6        # arm inner face pushed this far into the hair, then cut to the hair's shape (glue seat)
EAR_PAST = 0.0      # the arm ends this far past the top of the ear
OPEN = 0.22
VX = 0.07

name = sys.argv[1]
ONE = "--one" in sys.argv
R3 = "--r3" in sys.argv       # owner 2026-12-02: "this frame was perfect" (the earlier r3 print): copy ITS frame outline     # owner 2026-12-02: one piece (arms joined), printed standing up with supports
t_start = time.time()


def log(*a):
    print(*a, flush=True)


z = np.load(H / "src.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
sc = raycam.scene_of(V, F)
m = dict(np.load(H / f"masks2_{name}.npz"))
mp = np.load(H / f"maps_{name}.npz")
r, u, d, p0, PX = m["r"], m["u"], m["d"], m["p0"], float(m["px"])
M = m["M"]
Hh, W = M.shape
HW, HHH = float(m["hw"]), float(m["hh"])
fx = (np.arange(W) + 0.5) * PX - HW
fy = HHH - (np.arange(Hh) + 0.5) * PX


def disk(rad_px):
    k = int(np.ceil(rad_px))
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    return xx * xx + yy * yy <= rad_px * rad_px


def extrap(a, valid):
    idx = ndimage.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    return a[tuple(idx)]


def sdist(mask, px):
    """signed distance (mm), positive inside."""
    return (ndimage.distance_transform_edt(mask) - ndimage.distance_transform_edt(~mask)) * px


# ---------------------------------------------------------------- front frame (image in the glasses' front view)
fmed = float(np.nanmedian(mp["front"][M]))
t1r = mp["t1"] - fmed
valid = M & np.isfinite(m["tf"]) & np.isfinite(m["tb"])
tf0 = extrap(m["tf"], valid)
# the joints where the old frame was fused to the nose (marks.py): black marks on the print after the cut
mark = np.load(H / f"marks_{name}.npy")
t1m = np.load(H / f"t1r_{name}.npy")
markd = ndimage.binary_dilation(mark, disk(MARK_PAD / PX)) & (t1m < tf0 + 6.0)
Mf = M | mark
Mc = ndimage.binary_closing(Mf, disk(CLOSE / PX)) | Mf
log(f"{name}: joint marks on the nose {mark.sum() * PX * PX:.1f} mm2 (front view); nose pads cover them + {MARK_PAD} mm")
Mc_old = Mc.copy()                                         # the OLD (v11) frame: what the owner cut off
fit_mask, fit_t = None, None
if R3:
    R = np.load(H / f"r3mask_{name}.npy")
    lab_, n_ = ndimage.label(R)
    sz_ = ndimage.sum(R, lab_, range(1, n_ + 1)) * PX * PX
    R = np.isin(lab_, 1 + np.flatnonzero(sz_ > 2.0))
    holes_ = ndimage.binary_fill_holes(R) & ~R
    hl_, nh_ = ndimage.label(holes_)
    hs_ = ndimage.sum(holes_, hl_, range(1, nh_ + 1)) * PX * PX
    R |= np.isin(hl_, 1 + np.flatnonzero(hs_ < 6.0))
    r3t = np.load(H / f"r3t1_{name}.npy")
    fit_mask = R & np.isfinite(r3t) & (np.abs(r3t - np.nanmedian(r3t[R])) < 3.0)
    fit_t = r3t
    Mf = R | mark
    Mc = ndimage.binary_closing(Mf, disk(CLOSE / PX)) | Mf
    log(f"  frame outline: the EARLIER r3 print's frame ({R.sum() * PX * PX:.1f} mm2 face-on), not the v11 trace")
tf = ndimage.median_filter(tf0, 9)
tb = extrap(m["tb"], valid)
tsv = M & np.isfinite(m["ts"]) & (m["ts"] < 40)
ts = extrap(np.where(tsv, m["ts"], 99.0), tsv)
Mw0 = ndimage.binary_dilation(Mc, disk(WIDEN / PX)) | markd
Mw1 = ndimage.binary_closing(Mw0, disk(0.6 / PX)) | Mw0
Mw = ndimage.gaussian_filter(sdist(Mw1, PX), 0.3 / PX) > 0.0
Mw |= ndimage.binary_dilation(Mc, disk(WIDEN / PX)) | ndimage.binary_dilation(mark, disk(0.2 / PX))
markd = Mw & ~ndimage.binary_dilation(Mc, disk(WIDEN / PX))     # the cover = what the smooth outline adds
GX, GY = np.meshgrid(fx, fy)
A = np.c_[GX[valid], GY[valid], np.ones(valid.sum())]
coef, *_ = np.linalg.lstsq(A, tf[valid], rcond=None)
shift = 0.0
PAD_MIN = 0.45
okm = ndimage.binary_dilation(mark, disk(0.15 / PX)) & np.isfinite(t1m) & (t1m < tf0 + 6.0)
delta = np.where(okm, np.minimum(0.0, (t1m - PAD_MIN) - tf), 0.0)
delta = ndimage.gaussian_filter(ndimage.minimum_filter(delta, size=int(0.8 / PX)), 0.3 / PX)
# the traced front is lumpy (the old Tripo frame surface): owner 2026-12-02 "why the frame seems broken uneven".
# Fit a smooth curved surface (cubic in x, quadratic in y, robust) and use THAT as the front.
def _terms(x, y):
    return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y, x ** 3, x * x * y, x * y * y], -1)
_fm = fit_mask if fit_mask is not None else valid
_ft = fit_t if fit_t is not None else tf
_w = np.ones(_fm.sum())
_xs, _ys, _ts = GX[_fm], GY[_fm], _ft[_fm]
for _ in range(6):
    _c, *_ = np.linalg.lstsq(_terms(_xs, _ys) * _w[:, None], _ts * _w, rcond=None)
    _res = _ts - _terms(_xs, _ys) @ _c
    _sd = 1.4826 * np.median(np.abs(_res)) + 1e-6
    _w = 1.0 / np.maximum(1.0, np.abs(_res) / (2.0 * _sd))
front_s = _terms(GX, GY) @ _c
log(f"  smooth front: the traced front was lumpy by {np.sqrt(np.mean(_res ** 2)):.2f} mm RMS "
    f"(p95 {np.percentile(np.abs(_res), 95):.2f}); replaced by a smooth fitted surface")
# over the nose marks the front comes forward so the cover is >= PAD_MIN thick (relative to the smooth front now)
delta = np.where(okm, np.minimum(0.0, (t1m - PAD_MIN) - front_s), 0.0)
delta = ndimage.gaussian_filter(ndimage.minimum_filter(delta, size=int(0.8 / PX)), 0.3 / PX)
plane = front_s + np.minimum(delta, 0.0)
log(f"  front brought forward up to {-delta.min():.2f} mm over the nose marks")
tb_old = tb.copy()
tb = np.maximum(plane + DEPTH, ndimage.gaussian_filter(np.maximum(tb, plane + DEPTH), 0.5 / PX))
log(f"  front: the traced curved front; brought forward up to {-delta.min():.2f} mm only over the nose marks")
back = np.maximum(tb, plane + DEPTH)
pad = Mw & (ts - back <= PAD_REACH)
back = np.where(pad, ts + PAD_SINK, back)
# nose pads: off the old rim, down onto whatever the front ray meets first (the cut joint, or the nose skin)
npad = markd & ~M
back = np.where(npad, t1m + PAD_SINK, back)
pad |= npad
# what the old glasses occupied (not head): rim from its front to its back; at a joint, the stub down to 0.25 mm
# behind the visible cut; nose skin under a pad is head
old_lo = tf - 0.15
old_hi = np.where(Mc_old & ~M, np.minimum(tb_old, ts), tb_old) + 0.15
old_hi = np.where(mark & ~M, t1m + 0.25, old_hi)
old_fp = ndimage.binary_dilation(Mc_old, disk(1.5))
log(f"  front: {Mc.sum() * PX * PX:.1f} -> {Mw.sum() * PX * PX:.1f} mm2 face-on; contact pads {pad.sum() * PX * PX:.1f} mm2")
sdF = sdist(Mw, PX)

# ---------------------------------------------------------------- temple arms: straight bars from the hinge over the
# hair to just past the top of the ear (owner 2026-12-02: arms "till ear so it goes in hair", glue hidden on black).
# The hair profile along each arm line comes from sideprof.py (rays cast from inside the head).
sp = np.load(H / f"sideprof_{name}.npz")
tem = {}
for side, sgn in (("L", -1), ("R", +1)):
    TM, T, Yv = m[f"{side}_TM"], m[f"{side}_T"], m[f"{side}_Y"]
    xo_e = extrap(m[f"{side}_xo"], TM)
    ex_e = extrap(np.where(TM, m[f"{side}_ex"], 0), TM)
    xcol = Mc & ((sgn * GX) > (sgn * GX[Mc]).max() - 2.5)
    t_s = float(np.median(back[xcol])) - T_OVERLAP
    a_, b_ = [float(v) for v in sp[f"{side}_line"]]
    PT, PY, XS, LAB, INS = sp[f"{side}_T"], sp[f"{side}_Y"], sp[f"{side}_xs"], sp[f"{side}_lab"], sp[f"{side}_in"]

    def at(t, y):
        return (int(np.clip(round((PY[0] - y) / PX), 0, len(PY) - 1)),
                int(np.clip(round((t - PT[0]) / PX), 0, len(PT) - 1)))
    tl = np.arange(4.0, 46.0, 0.1)
    labl = np.array([LAB[at(t, a_ * t + b_)] if INS[at(t, a_ * t + b_)] else -1 for t in tl])
    run = np.array([np.all(labl[i:i + 30] == 1) for i in range(len(tl))])
    t_hair = float(tl[np.argmax(run)])
    arm_cols = TM[:, (T > 3.0) & (T < T[TM.any(0)].max() - 1.0)]
    h_old = float(np.median(arm_cols.sum(0)[arm_cols.any(0)]) * PX)
    h_arm = max(h_old + 2 * T_H_ADD, 1.6)
    # the ear: skin behind the hairline, below the arm line.  The arm ends where the ear reaches the arm's lower edge
    # (it meets the front of the ear); if the ear stays lower, it ends above the ear's highest point.
    gaps = []
    for t in np.arange(t_hair + 4.0, t_hair + 22.0, 0.25):
        r0, c0 = at(t, a_ * t + b_)
        rows = np.arange(r0, min(len(PY), r0 + int(9 / PX)))
        skin = rows[(LAB[rows, c0] == 0) & INS[rows, c0]]
        if len(skin):
            gaps.append((float(t), float((a_ * t + b_) - PY[skin.min()])))
    gaps = np.array(gaps) if gaps else np.zeros((0, 2))
    touch = gaps[gaps[:, 1] < h_arm / 2 + 0.2] if len(gaps) else gaps
    if len(touch):
        t_e, ear = float(touch[0, 0]) + EAR_PAST, f"meets the front of the ear at t={touch[0, 0]:.1f}"
    elif len(gaps) and gaps[:, 1].min() < 7.0:
        k = int(np.argmin(gaps[:, 1]))
        t_e, ear = float(gaps[k, 0]) + EAR_PAST, f"ends above the ear top (t={gaps[k, 0]:.1f}, {gaps[k, 1]:.1f} mm below)"
    else:
        t_e, ear = t_hair + 9.0, "no ear found below the arm line"
    st = TM & (T[None, :] >= t_s) & (T[None, :] <= t_s + 3.0)
    xo_s = float(np.median(xo_e[st]))
    hb = int(h_arm / 2 / PX)
    tq = np.arange(t_s, t_e + 1e-6, 0.1)
    hair = np.full(len(tq), -np.inf)
    for i, t in enumerate(tq):
        r0, c0 = at(t, a_ * t + b_)
        win = (slice(max(0, r0 - hb), r0 + hb + 1), c0)
        okb = np.isfinite(XS[win]) & INS[win]
        if t >= t_hair - 1.0:
            okb &= LAB[win] == 1                   # rest on the HAIR; the ear may stick out further
        if okb.any():
            hair[i] = float(XS[win][okb].max())
    need_o = np.where(tq >= t_hair - 1.0, hair + T_W, hair + T_W + 0.3)    # stay clear of the skin before the hair
    need_o[0] = max(need_o[0], xo_s)
    pts = [(t_s, xo_s)] + [(float(t), float(v)) for t, v in zip(tq, need_o) if np.isfinite(v)]
    pts.sort()
    hull = []                                      # upper convex hull (monotone chain)
    for p in pts:
        while len(hull) >= 2 and ((hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1])
                                  - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0])) >= 0:
            hull.pop()
        hull.append(p)
    hull = np.array(hull)
    hair_e = float(hair[-1])
    xo_end = float(np.interp(t_e, hull[:, 0], hull[:, 1]))
    tem[side] = dict(TM=TM, T=T, Y=Yv, xo=xo_e, ex=ex_e, sgn=sgn, t_s=t_s, t_e=t_e, t_hair=t_hair, a=a_, b=b_,
                     h=h_arm, xo_s=xo_s, xo_end=xo_end, hull=hull)
    log(f"  arm {side}: straight from t={t_s:.1f} to t={t_e:.1f} mm ({ear}); hairline at t={t_hair:.1f}; "
        f"height {h_old:.2f} -> {h_arm:.2f} mm, thickness {T_W} mm (+{T_SINK} into the hair from the hairline, cut to "
        f"its shape); outer face |x| {xo_s:.2f} -> {xo_end:.2f} (hair there {hair_e:.2f}); bends at t="
        f"{', '.join(f'{v:.1f}' for v in hull[1:-1, 0])}")

# ---------------------------------------------------------------- voxel grid in the glasses frame
xs_all = [fx[Mw.any(0)].min() - 1.0, fx[Mw.any(0)].max() + 1.0]
for s in tem.values():
    xs_all += [s["sgn"] * (max(s["hull"][:, 1].max(), s["xo"][s["TM"]].max()) + 0.6),
               s["sgn"] * (s["hull"][:, 1].min() - T_W - T_SINK - 0.6)]
ys_all = [fy[Mw.any(1)].min() - 1.0, fy[Mw.any(1)].max() + 1.0]
for s in tem.values():
    yl = [s["a"] * s["t_s"] + s["b"], s["a"] * s["t_e"] + s["b"]]
    ys_all += [min(yl) - s["h"] / 2 - 0.8, max(yl) + s["h"] / 2 + 0.8, s["Y"][s["TM"].any(1)].min() - 0.5,
               s["Y"][s["TM"].any(1)].max() + 0.5]
x0, x1, y0, y1 = min(xs_all), max(xs_all), min(ys_all), max(ys_all)
t1g = max(max(s["t_e"], s["T"][s["TM"].any(0)].max()) for s in tem.values()) + 0.8
t0g = float(np.nanmin(plane[Mw])) - 0.6
gx, gy, gt = np.arange(x0, x1, VX), np.arange(y0, y1, VX), np.arange(t0g, t1g, VX)
nx, ny, nt = len(gx), len(gy), len(gt)
log(f"  grid {nx} x {ny} x {nt} = {nx * ny * nt / 1e6:.1f} M voxels at {VX} mm")

# inside test: per (x,y) column, every crossing along +d starting far in front of the face (watertight model)
CX, CY = np.meshgrid(gx, gy, indexing="ij")
T_OFF = t0g - 80.0
org = p0[None] + CX.reshape(-1, 1) * r + CY.reshape(-1, 1) * u + d * T_OFF
alive = np.ones(len(org), bool)
tcur = np.zeros(len(org))
o = org.copy()
cnt = np.zeros((nx * ny, nt + 1), np.int16)
for it in range(80):
    idx = np.flatnonzero(alive)
    if not len(idx):
        break
    res = sc.run(o[idx].astype(np.float32), np.repeat(d[None], len(idx), 0).astype(np.float32), output=1)
    h = res["geomID"] >= 0
    th = res["tfar"].astype(float)
    alive[idx[~h]] = False
    ih = idx[h]
    tcur[ih] += th[h]
    tworld = tcur[ih] + T_OFF
    np.add.at(cnt, (ih, np.minimum(np.searchsorted(gt, tworld), nt)), 1)
    tcur[ih] += 1e-4
    alive[ih] &= tworld < t1g + 1
    o[ih] = org[ih] + d * tcur[ih, None]
inside = (np.cumsum(cnt[:, :nt], axis=1, dtype=np.int16) % 2 == 1).reshape(nx, ny, nt)
del cnt
log(f"  inside test done ({time.time() - t_start:.0f} s)")

# sample front-view images at the voxel columns (bilinear)
colf = (gx + HW) / PX - 0.5
rowf = (HHH - gy) / PX - 0.5
CC, RR = np.meshgrid(colf, rowf, indexing="ij")            # (nx, ny)


def samp(img, order=1):
    return ndimage.map_coordinates(img.astype(np.float32), [RR, CC], order=order, mode="nearest")


T3 = gt[None, None, :].astype(np.float32)
pl, bk = samp(plane), samp(back)
S = np.minimum(samp(sdF)[:, :, None], np.minimum(T3 - pl[:, :, None], bk[:, :, None] - T3))
# old glasses (not head): the old frame's footprint and depth range, and the old arms
Mold = samp(old_fp, 0) > 0.5
old = Mold[:, :, None] & (T3 >= samp(old_lo, 0)[:, :, None]) & (T3 <= samp(old_hi, 0)[:, :, None])
for side, s in tem.items():
    T, Yv = s["T"], s["Y"]
    cf = (gt - T[0]) / PX
    rf = (Yv[0] - gy) / PX
    R2, C2 = np.meshgrid(rf, cf, indexing="ij")            # (ny, nt)

    def samp2(img, order=1):
        return ndimage.map_coordinates(img.astype(np.float32), [R2, C2], order=order, mode="nearest")
    inb = ((gy <= Yv[0]) & (gy >= Yv[-1]))[:, None] & ((gt >= T[0]) & (gt <= T[-1]))[None, :]
    xo, exo = samp2(s["xo"]), samp2(s["ex"])
    ax_ = (s["sgn"] * gx[:, None, None]).astype(np.float32)
    TMo = (samp2(ndimage.binary_dilation(s["TM"], disk(1.5)), 0) > 0.5) & inb
    old |= TMo[None] & (ax_ <= xo[None] + 0.15) & (ax_ >= (xo - exo)[None] - 0.15)
    # the new arm: a box swept along t, its outer face moving linearly from the hinge to the hair above the ear
    ti = np.flatnonzero((gt >= s["t_s"] - VX) & (gt <= s["t_e"] + VX))
    yl = [s["a"] * s["t_s"] + s["b"], s["a"] * s["t_e"] + s["b"]]
    yi = np.flatnonzero((gy >= min(yl) - s["h"]) & (gy <= max(yl) + s["h"]))
    xr = [s["hull"][:, 1].min() - T_W - T_SINK - 0.3, s["hull"][:, 1].max() + 0.3]
    xi = np.flatnonzero((s["sgn"] * gx >= xr[0]) & (s["sgn"] * gx <= xr[1]))
    tt = gt[ti][None, None, :].astype(np.float32)
    yy = gy[yi][None, :, None].astype(np.float32)
    axs = (s["sgn"] * gx[xi])[:, None, None].astype(np.float32)
    outer = np.interp(gt[ti], s["hull"][:, 0], s["hull"][:, 1]).astype(np.float32)[None, None, :]
    sink = np.where(tt >= s["t_hair"] - 0.5, T_SINK, 0.0).astype(np.float32)
    t_j = s["t_s"] + T_OVERLAP + STUB                    # the joint plane
    s["t_j"] = t_j
    jw = np.clip((t_j + FLARE + 1.0 - tt) / 1.0, 0.0, 1.0).astype(np.float32)   # 1 at the joint block, tapers to 0
    ww = T_W + J_W_ADD * jw
    yc = s["a"] * tt + s["b"]
    # the joint block grows UP and IN only: the arm's bottom edge stays one straight line (it prints standing on it)
    vert = np.minimum(yc + s["h"] / 2 + J_H_ADD * jw - yy, yy - (yc - s["h"] / 2))
    fa = np.minimum(np.minimum(tt - s["t_s"], s["t_e"] - tt),
                    np.minimum(vert, np.minimum(outer - axs, axs - (outer - ww - sink))))
    blk3 = S[np.ix_(xi, yi, ti)]
    S[np.ix_(xi, yi, ti)] = np.maximum(blk3, fa)
    del blk3, fa
head = inside & ~old
del inside, old
Dh = (ndimage.distance_transform_edt(~head) * VX).astype(np.float32)
solid_before = (S > 0).sum()
np.minimum(S, Dh - VX / 2 - CLEAR, out=S)
cut = solid_before - (S > 0).sum()
del Dh
# opening: drop slivers thinner than about 2*OPEN
core = S > OPEN
Dc = (ndimage.distance_transform_edt(~core) * VX).astype(np.float32)
np.minimum(S, OPEN + VX - Dc, out=S)
del Dc, core
for side, s in (() if ONE else tem.items()):          # 0.1 mm cut at each joint plane, inside the arm's band
    ti = np.flatnonzero(np.abs(gt - s["t_j"]) <= GAPJ / 2 + VX)
    yl = [s["a"] * s["t_s"] + s["b"], s["a"] * s["t_e"] + s["b"]]
    yi = np.flatnonzero((gy >= min(yl) - s["h"] - 1) & (gy <= max(yl) + s["h"] + 1))
    xr = [s["hull"][:, 1].min() - T_W - J_W_ADD - T_SINK - 0.5, s["hull"][:, 1].max() + 0.5]
    xi = np.flatnonzero((s["sgn"] * gx >= xr[0]) & (s["sgn"] * gx <= xr[1]))
    cutv = (np.abs(gt[ti] - s["t_j"]) - GAPJ / 2).astype(np.float32)[None, None, :]
    S[np.ix_(xi, yi, ti)] = np.minimum(S[np.ix_(xi, yi, ti)], cutv)
lab, nl = ndimage.label(S > 0)
sz = ndimage.sum(S > 0, lab, range(1, nl + 1))
order = np.argsort(sz)[::-1]
big = [1 + k for k in order if sz[k] * VX ** 3 > 5.0]
keep = np.isin(lab, big)
S[(S > 0) & ~keep] = -VX
log(f"  pieces: {[round(float(sz[k - 1]) * VX ** 3, 1) for k in big]} mm3 (front + arms); dropped "
    f"{(sz.sum() - sum(sz[k - 1] for k in big)) * VX ** 3:.2f} mm3 of crumbs")
log(f"  solid {keep.sum() * VX ** 3:.1f} mm3 in {len(big)} pieces; "
    f"cut away by the head + {CLEAR} mm: {cut * VX ** 3:.1f} mm3 ({time.time() - t_start:.0f} s)")
# straight-back insertion (slid along +d onto the face): head in a column in front of that column's material
ar = np.arange(nt)[None, None, :]
has = keep.any(2)
lastnew = np.where(has, nt - 1 - np.argmax(keep[:, :, ::-1], axis=2), -1)
blk_cols = (head & (ar < lastnew[:, :, None])).any(2) & has
log(f"  slid straight back onto the face: head in the way in {blk_cols.sum() * VX * VX:.2f} mm2 of columns")
np.savez_compressed(H / f"vox_{name}.npz", keep=keep, gx=gx, gy=gy, gt=gt, p0=p0, r=r, u=u, d=d,
                    plane_coef=np.r_[coef[:2], coef[2] + shift], blk_cols=blk_cols, pad=pad, Mw=Mw, Mc=Mc, M=M)
del head
# ---------------------------------------------------------------- mesh, one piece at a time
from skimage import measure  # noqa: E402


def mesh_piece(Sk):
    Sp = np.pad(Sk, 2, constant_values=-1.0)
    vv, ff, _, _ = measure.marching_cubes(Sp, 0.0, spacing=(VX, VX, VX))
    vv = vv - 2 * VX + np.array([gx[0], gy[0], gt[0]])
    Wv = p0[None] + vv[:, :1] * r + vv[:, 1:2] * u + vv[:, 2:3] * d
    nv = len(Wv)
    ii = np.r_[ff[:, 0], ff[:, 1], ff[:, 2], ff[:, 1], ff[:, 2], ff[:, 0]]
    jj = np.r_[ff[:, 1], ff[:, 2], ff[:, 0], ff[:, 0], ff[:, 1], ff[:, 2]]
    Adj = sparse.csr_matrix((np.ones(len(ii)), (ii, jj)), shape=(nv, nv))
    Adj.data[:] = 1.0
    deg = np.asarray(Adj.sum(1)).ravel()
    for _ in range(8):
        for lam in (0.5, -0.53):
            Wv = Wv + lam * (Adj @ Wv / deg[:, None] - Wv)
    e1 = Wv[ff[:, 1]] - Wv[ff[:, 0]]
    e2 = Wv[ff[:, 2]] - Wv[ff[:, 0]]
    vol = np.einsum("ij,ij->i", Wv[ff[:, 0]], np.cross(e1, e2)).sum() / 6
    if vol < 0:
        ff = ff[:, ::-1]
        vol = -vol
    return Wv, ff.astype(np.int64), vol


pieces = {}
for k in big:
    Sk = np.where(lab == k, S, -VX).astype(np.float32)
    Wv, ff, vol = mesh_piece(Sk)
    c = Wv.mean(0)
    xloc = (c - p0) @ r
    tloc = (c - p0) @ d
    nm = "pair" if ONE else ("front" if tloc < 4.0 else ("armL" if xloc < 0 else "armR"))
    pieces[nm] = (Wv, ff)
    log(f"  {nm}: {len(Wv):,} verts {len(ff):,} faces, {vol:.1f} mm3")
pn = coef[0] * r + coef[1] * u - d
pn /= np.linalg.norm(pn)
out = {"front_n": pn, "r": r, "u": u, "d": d, "p0": p0}
for nm, (Wv, ff) in pieces.items():
    out[f"{nm}_v"] = Wv.astype(np.float32)
    out[f"{nm}_f"] = ff.astype(np.int32)
for side, s in tem.items():
    out[f"arm{side}_slope"] = np.float64(s["a"])
np.savez(H / (f"new3one_{name}.npz" if ONE else f"new3_{name}.npz"), **out)
# all pieces together (fit pictures, mark check)
VV, FF, off = [], [], 0
for nm, (Wv, ff) in pieces.items():
    VV.append(Wv)
    FF.append(ff + off)
    off += len(Wv)
np.savez(H / (f"new_one_{name}.npz" if ONE else f"new_{name}.npz"), v=np.vstack(VV).astype(np.float32), f=np.vstack(FF).astype(np.int32), front_n=pn)
log(f"  wrote new3_{name}.npz ({time.time() - t_start:.0f} s)")
