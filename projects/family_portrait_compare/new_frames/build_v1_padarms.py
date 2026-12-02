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
usage: python build.py dad|mom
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

WIDEN, DEPTH, PAD_REACH, PAD_SINK, CLEAR, CLOSE = 0.10, 2.0, 1.5, 0.4, 0.12, 0.8
MARK_PAD = 0.7      # the nose pads cover each joint mark (marks.py) and this much around it
T_W, T_H_ADD, T_END, T_OVERLAP = 1.6, 0.15, 0.4, 0.8
OPEN = 0.22
VX = 0.07

name = sys.argv[1]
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
tf = ndimage.median_filter(tf0, 9)
tb = extrap(m["tb"], valid)
tsv = M & np.isfinite(m["ts"]) & (m["ts"] < 40)
ts = extrap(np.where(tsv, m["ts"], 99.0), tsv)
Mw = ndimage.binary_dilation(Mc, disk(WIDEN / PX)) | markd
GX, GY = np.meshgrid(fx, fy)
A = np.c_[GX[valid], GY[valid], np.ones(valid.sum())]
coef, *_ = np.linalg.lstsq(A, tf[valid], rcond=None)
plane = coef[0] * GX + coef[1] * GY + coef[2]
shift = float(((tf - plane)[Mc]).min())
plane = plane + shift
# the joint marks sit almost at the old front (mom's nose bridge comes as far forward as the old frame): bring the
# flat front at least PAD_MIN in front of every mark so the pad over it is a real layer, not a sliver
PAD_MIN = 0.5
okm = ndimage.binary_dilation(mark, disk(0.15 / PX)) & np.isfinite(t1m) & (t1m < tf0 + 6.0)
need = float(min(0.0, ((t1m - PAD_MIN) - plane)[okm].min())) if okm.any() else 0.0
plane = plane + need
log(f"  front moved forward {-need:.2f} mm so the pads over the marks are >= {PAD_MIN} mm thick")
prot = (tf - plane)[valid]
log(f"  flat front plane: new material in front of the old front median {np.median(prot):.2f} mm, max {prot.max():.2f} mm")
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
old_hi = np.where(Mc & ~M, np.minimum(tb, ts), tb) + 0.15
old_hi = np.where(mark & ~M, t1m + 0.25, old_hi)
old_fp = ndimage.binary_dilation(Mc, disk(1.5))
log(f"  front: {Mc.sum() * PX * PX:.1f} -> {Mw.sum() * PX * PX:.1f} mm2 face-on; contact pads {pad.sum() * PX * PX:.1f} mm2")
sdF = sdist(Mw, PX)

# ---------------------------------------------------------------- temple arms (image in each side view)
tem = {}
for side, sgn in (("L", -1), ("R", +1)):
    TM = m[f"{side}_TM"]
    T = m[f"{side}_T"]
    Yv = m[f"{side}_Y"]
    xo_e = extrap(m[f"{side}_xo"], TM)
    ex_e = extrap(np.where(TM, m[f"{side}_ex"], 0), TM)
    # the arm starts behind the front frame: its back at this end of the frame, minus an overlap
    xcol = Mc & ((sgn * GX) > (sgn * GX[Mc]).max() - 2.5)
    t_clip = float(np.median(back[xcol])) - T_OVERLAP
    TMa = TM & (T[None, :] >= t_clip)
    lab, nl = ndimage.label(TMa)
    sz = ndimage.sum(TMa, lab, range(1, nl + 1))
    TMa = lab == 1 + np.argmax(sz)
    TMw = ndimage.binary_dilation(TMa, disk(T_H_ADD / PX)) & (T[None, :] >= t_clip)
    tend = np.nonzero(TMa.any(0))[0].max()
    sh = int(round(T_END / PX))
    w2 = int(1.5 / PX)
    tail = np.zeros_like(TMw)
    tail[:, tend - w2:tend + 1] = TMw[:, tend - w2:tend + 1]
    for k in range(1, sh + 1):
        TMw[:, k:] |= tail[:, :-k]
    w = np.maximum(ex_e, T_W)
    tem[side] = dict(TM=TM, TMw=TMw, T=T, Y=Yv, xo=xo_e, w=w, sgn=sgn, ex=ex_e, sd=sdist(TMw, PX))
    ys_, ts_ = np.nonzero(TMa)
    log(f"  temple {side}: arm t {t_clip:.1f}..{T[tend]:.1f} mm (+{T_END} into the hair), height {np.ptp(Yv[ys_]):.1f} mm "
        f"over its length; thickness {np.median(ex_e[TMa]):.2f} -> {np.median(w[TMa]):.2f} mm")

# ---------------------------------------------------------------- voxel grid in the glasses frame
xs_all = [fx[Mw.any(0)].min() - 1.0, fx[Mw.any(0)].max() + 1.0]
for s in tem.values():
    xs_all += [s["sgn"] * (s["xo"][s["TMw"]].max() + 0.6), s["sgn"] * (s["xo"][s["TMw"]].min() - s["w"][s["TMw"]].max() - 0.6)]
ys_all = [fy[Mw.any(1)].min() - 1.0, fy[Mw.any(1)].max() + 1.0]
for s in tem.values():
    ys_all += [s["Y"][s["TMw"].any(1)].min() - 0.8, s["Y"][s["TMw"].any(1)].max() + 0.8]
x0, x1, y0, y1 = min(xs_all), max(xs_all), min(ys_all), max(ys_all)
t1g = max(s["T"][s["TMw"].any(0)].max() for s in tem.values()) + 0.8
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
    sdT = np.where(inb, samp2(s["sd"]), -5.0)
    xo, w, exo = samp2(s["xo"]), samp2(s["w"]), samp2(s["ex"])
    ax_ = (s["sgn"] * gx[:, None, None]).astype(np.float32)
    F2 = np.minimum(sdT[None], np.minimum(xo[None] - ax_, ax_ - (xo - w)[None]))
    np.maximum(S, F2, out=S)
    TMo = (samp2(ndimage.binary_dilation(s["TM"], disk(1.5)), 0) > 0.5) & inb
    old |= TMo[None] & (ax_ <= xo[None] + 0.15) & (ax_ >= (xo - exo)[None] - 0.15)
    del F2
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
lab, nl = ndimage.label(S > 0)
sz = ndimage.sum(S > 0, lab, range(1, nl + 1))
keep = lab == 1 + np.argmax(sz)
S[(S > 0) & ~keep] = -VX
log(f"  solid {keep.sum() * VX ** 3:.1f} mm3 (dropped {nl - 1} crumbs, {(sz.sum() - sz.max()) * VX ** 3:.2f} mm3); "
    f"cut away by the head + {CLEAR} mm: {cut * VX ** 3:.1f} mm3 ({time.time() - t_start:.0f} s)")
# straight-back insertion (slid along +d onto the face): head in a column in front of that column's material
ar = np.arange(nt)[None, None, :]
has = keep.any(2)
lastnew = np.where(has, nt - 1 - np.argmax(keep[:, :, ::-1], axis=2), -1)
blk_cols = (head & (ar < lastnew[:, :, None])).any(2) & has
log(f"  slid straight back onto the face: head in the way in {blk_cols.sum() * VX * VX:.2f} mm2 of columns")
np.savez_compressed(H / f"vox_{name}.npz", keep=keep, gx=gx, gy=gy, gt=gt, p0=p0, r=r, u=u, d=d,
                    plane_coef=np.r_[coef[:2], coef[2] + shift], blk_cols=blk_cols, pad=pad, Mw=Mw, Mc=Mc, M=M)
del head, lab
# ---------------------------------------------------------------- mesh
from skimage import measure  # noqa: E402
Sp = np.pad(S, 2, constant_values=-1.0)
vv, ff, _, _ = measure.marching_cubes(Sp, 0.0, spacing=(VX, VX, VX))
vv = vv - 2 * VX + np.array([gx[0], gy[0], gt[0]])
Wv = p0[None] + vv[:, :1] * r + vv[:, 1:2] * u + vv[:, 2:3] * d
nv = len(Wv)
ii = np.r_[ff[:, 0], ff[:, 1], ff[:, 2], ff[:, 1], ff[:, 2], ff[:, 0]]
jj = np.r_[ff[:, 1], ff[:, 2], ff[:, 0], ff[:, 0], ff[:, 1], ff[:, 2]]
Adj = sparse.csr_matrix((np.ones(len(ii)), (ii, jj)), shape=(nv, nv))
Adj.data[:] = 1.0
deg = np.asarray(Adj.sum(1)).ravel()
for _ in range(4):
    for lam in (0.5, -0.53):
        Wv = Wv + lam * (Adj @ Wv / deg[:, None] - Wv)
e1 = Wv[ff[:, 1]] - Wv[ff[:, 0]]
e2 = Wv[ff[:, 2]] - Wv[ff[:, 0]]
vol = np.einsum("ij,ij->i", Wv[ff[:, 0]], np.cross(e1, e2)).sum() / 6
if vol < 0:
    ff = ff[:, ::-1]
    vol = -vol
pn = coef[0] * r + coef[1] * u - d                         # front plane normal, pointing out of the front
pn /= np.linalg.norm(pn)
log(f"  mesh {nv:,} verts {len(ff):,} faces, volume {vol:.1f} mm3 ({time.time() - t_start:.0f} s)")
np.savez(H / f"new_{name}.npz", v=Wv.astype(np.float32), f=ff.astype(np.int32), front_n=pn)
