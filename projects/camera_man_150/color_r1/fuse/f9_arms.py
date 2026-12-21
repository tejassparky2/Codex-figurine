"""camera man copy of family_70th fuse70.py (2026-12-21): ARM-to-head joins only (hinge sections 0.7-0.8 mm2 failed the fragile gate).
Family 70th: fuse each pair of glasses to the face so it cannot snap (owner rule 2026-12-02 after family #00025's
printed glasses broke at support removal; memory glasses-must-be-fused).

Per person (part npz, alone): find the pair's forward axis from the rim fronts; front-view mask of the rims (first hit
frame colour, exit within 3 mm, a gap behind); side-view masks of the arms (rays from outside).  The fill:
  * behind every rim pixel whose face is within GMAX mm: frame back - OVER  ->  face + SINK;
  * between every arm pixel and the head side within GMAX_ARM mm: arm inner face + OVER  ->  head surface - SINK.
The fill is meshed (marching cubes on a VX grid in the pair's own frame) and unioned with the part (manifold3d); new
faces take the frame colour, every old face keeps its colour.  From the front the fill sits behind the rims.
usage: python fuse70.py <name> <frame_label> [--dry]      (reads ../parts/<name>.npz, writes ../parts/<name>.npz;
       the original is kept as ../parts_prefuse/<name>.npz)
"""
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/projects/family_70th_birthday/color/glasses_fuse")
import raycam  # noqa: E402

GMAX, GMAX_ARM, OVER, SINK, VX, PX = 0.0, 1.0, 0.25, 0.35, 0.06, 0.05   # camera man: NO rim-to-face joins (they showed through the lenses)
import os  # noqa: E402
# 2026-12-02 (grandpa, "strong enough to survive support and shipping?"): arms joined wherever the head is within
# GMAX_ARM (env), the UPPER rims to brow/forehead within GMAX_UP (env), and the LOWER rims wherever the cheek is within
# GMAX_LOW (env; 0 = off), not at the outer ends (joins there showed as black "wings" in 3/4 views).
GMAX_ARM = float(os.environ.get("GMAX_ARM", GMAX_ARM))
GMAX_LOW = float(os.environ.get("GMAX_LOW", 0.0))
GMAX_UP = float(os.environ.get("GMAX_UP", 0.0))     # upper rims to brow/forehead (skin or black brows), not the ends
ARM_MIN = 1.5   # every arm at least this thick (thickened on its inner side, hidden)
DEEP, ARM_ADD = 0.0, 0.8   # free rim stretches 1.5 mm deeper behind; free arm stretches 0.8 mm thicker inward
WMIN, DMIN, INSET = 0.0, 0.0, 0.5   # camera man: no rim widening / deepening here (deepen_frame did it; widening looked craggy)   # rims at least as wide as the earlier family-of-3 print (r3: ~1.2-1.3 mm) and
# 1.6 mm deep; the join to the face sits >= INSET mm back from the lens opening and only on SKIN (never the eyes)
# owner 2026-12-02: frames that never break, at support removal or in shipping: attach the rims wherever the face
# is within 4 mm and the arms wherever the head is within 5 mm (the earlier r3 print, attached, survived)
name, FL = sys.argv[1], int(sys.argv[2])
dry = "--dry" in sys.argv
t0 = time.time()
src = H.parent / "parts" / f"{name}.npz"
bak = H.parent / "parts_prefuse" / f"{name}.npz"
if bak.exists():
    src_use = bak                      # always start from the unfused part
else:
    src_use = src
z = dict(np.load(src_use))
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
sc = raycam.scene_of(V, F)
c = V[F].mean(1)
nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
ar = np.linalg.norm(nrm, axis=1) / 2
nrm /= 2 * ar[:, None] + 1e-12
top = V[:, 2].max()


def cast(org, d):
    res = sc.run(org.astype(np.float32), np.repeat(np.asarray(d, np.float32)[None], len(org), 0), output=1)
    return res["geomID"] >= 0, res["tfar"].astype(float), res["primID"].astype(np.int64)


def three(org, d):
    h1, t1, p1 = cast(org, d)
    h2, t2, _ = cast(org + d * (t1 + 1e-3)[:, None], d)
    h3, t3, p3 = cast(org + d * (t1 + t2 + 2e-3)[:, None], d)
    return h1, t1, p1, np.where(h1 & h2, t2, np.inf), np.where(h1 & h2 & h3, t3, np.inf), p3


# ---- forward axis: frame-coloured faces in the head that face roughly -y, refined on the rim fronts
head = c[:, 2] > top - 45
cand = head & (L == FL) & (nrm[:, 1] < -0.7)
# rim fronts stand off: a ray from just behind them (inward) exits within 3 mm
fwd = np.array([0, -1.0, 0])
for _ in range(4):
    sel = cand & (nrm @ fwd > 0.9)
    fwd = (nrm[sel] * ar[sel, None]).sum(0)
    fwd /= np.linalg.norm(fwd)
d = -fwd
up = np.array([0, 0, 1.0]) - d[2] * d
up /= np.linalg.norm(up)
r = np.cross(d, up)
# front mask on a grid around the frame-coloured head faces
P = c[cand]
cen = (P * ar[cand, None]).sum(0) / ar[cand].sum()
HW, HHH = 30.0, 16.0
W, Hh = int(2 * HW / PX), int(2 * HHH / PX)
gx, gy = np.meshgrid((np.arange(W) + 0.5) * PX - HW, HHH - (np.arange(Hh) + 0.5) * PX)
org = cen[None] + gx.reshape(-1, 1) * r + gy.reshape(-1, 1) * up - d * 60
h1, t1, p1, ex, gp, p3 = three(org, d)
blk = h1 & (L[np.maximum(p1, 0)] == FL)
M = (blk & (ex < 3.0) & (gp > 0.15)).reshape(Hh, W)
# strip lashes that touch the rim (grandma): thin bits (gone after an opening of radius 0.3 mm) that reach more
# than 0.7 mm in from the frame's OUTER edge, i.e. into the lens opening.  Thin rim stretches stay.
_k = int(np.ceil(0.3 / PX)); _a, _b = np.mgrid[-_k:_k + 1, -_k:_k + 1]
_thin = M & ~ndimage.binary_opening(M, (_a ** 2 + _b ** 2) <= _k * _k)
_dext = ndimage.distance_transform_edt(ndimage.binary_fill_holes(M)) * PX
_lash = _thin & (_dext > 0.7)
_ll, _nl = ndimage.label(_lash)
_lash = ndimage.binary_dilation(_lash, iterations=1) & _thin
M &= ~_lash
print(f'  removed {_lash.sum() * PX * PX:.2f} mm2 of lash spikes touching the rims')
lab, nl = ndimage.label(M)
sz = ndimage.sum(M, lab, range(1, nl + 1))
M = np.isin(lab, 1 + np.flatnonzero(sz * PX * PX > 2.0))     # both lenses even if the bridge is fused to the nose
# nothing inside a lens opening is frame (grandma's lashes stand off the eye and were picked up): drop components that
# lie mostly inside the holes of the bigger components
big = np.isin(lab, 1 + np.flatnonzero(sz * PX * PX > 8.0))
holes = ndimage.binary_fill_holes(big) & ~big
for k in np.unique(lab[M]):
    comp = lab == k
    if (comp & holes).sum() > 0.5 * comp.sum():
        M &= ~comp
        print(f"  dropped a {comp.sum() * PX * PX:.1f} mm2 piece inside a lens opening (lashes?)")
fmed = float(np.median(t1.reshape(Hh, W)[M]))
T1 = t1.reshape(Hh, W) - fmed
tf = T1
tb = (t1 + ex).reshape(Hh, W) - fmed
ts = (t1 + ex + gp).reshape(Hh, W) - fmed
lab_behind = np.where(np.isfinite(gp), L[np.maximum(p3, 0)], -1).reshape(Hh, W)
lab_first = np.where(h1, L[np.maximum(p1, 0)], -1).reshape(Hh, W)
# the arms seen from the front are lines running BACK: not rim (they get their own thickening)
M &= np.isfinite(tf) & (tf < 2.5)
valid = M & np.isfinite(tf) & np.isfinite(tb)
_idx = tuple(ndimage.distance_transform_edt(~valid, return_distances=False, return_indices=True))
tf_e = tf[_idx]
tb_e = np.maximum(tb[_idx], tf_e + DMIN)
ys, xs = np.nonzero(M)
X, Y = gx[ys, xs], gy[ys, xs]
from skimage.morphology import skeletonize  # noqa: E402
sk0 = skeletonize(M)
wmed = 2 * np.median(ndimage.distance_transform_edt(M)[sk0]) * PX
w_add = max(0.0, (WMIN - wmed) / 2)
k_ = int(np.ceil(w_add / PX))
_yy, _xx = np.mgrid[-k_:k_ + 1, -k_:k_ + 1]
Mw = (ndimage.binary_dilation(M, (_xx ** 2 + _yy ** 2) * PX * PX <= w_add ** 2 + 1e-9) | M) if w_add > 0 else M.copy()
ring = Mw & ~M
lens = ndimage.binary_fill_holes(Mw) & ~Mw
beh_lab = np.where(M, lab_behind, lab_first)
beh_t = np.where(M, ts, T1)
with np.errstate(invalid="ignore"):
    gap = beh_t - tb_e
inset = ndimage.distance_transform_edt(~lens) * PX >= INSET
_xc, _hw = 0.5 * (gx[M].min() + gx[M].max()), 0.5 * (gx[M].max() - gx[M].min())
outer = np.abs(gx - _xc) > 0.75 * _hw         # the frame's outer ends stay free (eye corners visible from the side)
fillF = Mw & np.isfinite(gap) & (gap <= GMAX) & (gap > 0.05) & np.isin(beh_lab, [0, FL]) & inset & ~outer   # skin, or black brows behind black frames (invisible)
if GMAX_LOW > 0:
    # lower rim = frame pixels below the lens opening in the same column (or below the frame's lens band at the ends)
    _lr = np.zeros_like(Mw)
    _has = lens.any(0)
    _bot = np.where(_has, Hh - 1 - np.argmax(lens[::-1], axis=0), -1)        # lowest lens row per column
    _rows = np.arange(Hh)[:, None]
    _lr |= _has[None] & (_rows > _bot[None])
    _lb = int(np.max(_bot[_has])) if _has.any() else Hh
    _lr |= ~_has[None] & (_rows > int(np.median(_bot[_has])) if _has.any() else False)
    fillLow = Mw & _lr & np.isfinite(gap) & (gap <= GMAX_LOW) & (gap > 0.05) & (beh_lab == 0) & inset & ~outer
    print(f"  lower rims joined to the cheek within {GMAX_LOW} mm: +{(fillLow & ~fillF).sum() * PX * PX:.1f} mm2 face-on")
    fillF = fillF | fillLow
if GMAX_UP > 0:
    _has = lens.any(0)
    _top = np.where(_has, np.argmax(lens, axis=0), Hh)                    # highest lens row per column
    _ur = _has[None] & (np.arange(Hh)[:, None] < _top[None])
    fillUp = Mw & _ur & np.isfinite(gap) & (gap <= GMAX_UP) & (gap > 0.05) & np.isin(beh_lab, [0, FL]) & inset & ~outer
    print(f"  upper rims joined to brow/forehead within {GMAX_UP} mm: +{(fillUp & ~fillF).sum() * PX * PX:.1f} mm2 face-on")
    fillF = fillF | fillUp
print(f"{name}: forward {fwd.round(3)}; rims face-on {M.sum() * PX * PX:.1f} mm2, {np.ptp(X):.1f} x {np.ptp(Y):.1f} mm; "
      f"rim width {wmed:.2f} -> {max(wmed, WMIN):.2f} mm (+{w_add:.2f} each side); depth median "
      f"{np.median((tb - tf)[M]):.2f} -> {np.median((tb_e - tf_e)[Mw]):.2f} mm")
sk = skeletonize(Mw)
att = ndimage.binary_dilation(fillF, iterations=4)
free = sk & ~att
lab_f, nfree = ndimage.label(free, structure=np.ones((3, 3)))
runs = ndimage.sum(free, lab_f, range(1, nfree + 1)) * PX if nfree else np.array([0.0])
print(f"  rims joined to the SKIN along {(sk & att).sum() / max(1, sk.sum()) * 100:.0f} % of their centre line; longest "
      f"free span {runs.max():.1f} mm (free stretches made {DEEP} mm deeper)")
from PIL import Image  # noqa: E402
_im = np.full(M.shape + (3,), 235, np.uint8)
_im[Mw] = (90, 90, 90)
_im[fillF] = (60, 160, 60)
_im[ndimage.binary_dilation(free, iterations=2)] = (230, 30, 30)
Image.fromarray(_im).save(H / f"attach_{name}.png")
p0 = cen - d * 60 + d * fmed
# ---- arms: side masks from outside, each side
arms = {}
for side, sgn in (("L", -1), ("R", +1)):
    x_edge = X.max() if sgn > 0 else X.min()
    look = -sgn * r
    T = np.arange(-1, 34, PX) + PX / 2
    Yv = np.arange(Y.max() + 4, Y.min() - 4, -PX) - PX / 2
    gt_, gy_ = np.meshgrid(T, Yv)
    start = abs(x_edge) + 6.0
    org = p0[None] + gt_.reshape(-1, 1) * d + gy_.reshape(-1, 1) * up + r * (sgn * start)
    a1, at1, ap1, aex, agp, _ = three(org, look)
    ablk = a1 & (L[np.maximum(ap1, 0)] == FL)
    S = (ablk & (aex < 3.0) & (agp > 0.15)).reshape(gt_.shape)
    xo = (start - at1).reshape(gt_.shape)
    S &= (np.abs(xo - abs(x_edge)) < 5.0) & (gt_ > 1.0)
    lab, nl = ndimage.label(S)
    if nl == 0:
        print(f"  arm {side}: none found")
        continue
    sz = ndimage.sum(S, lab, range(1, nl + 1)) * PX * PX
    S = np.isin(lab, 1 + np.flatnonzero(sz > 2.0))
    if not S.any():
        print(f"  arm {side}: none found")
        continue
    agap = agp.reshape(gt_.shape)
    fillA = S & np.isfinite(agap) & (agap <= GMAX_ARM)
    arms[side] = dict(T=T, Y=Yv, S=S, fill=fillA, xo=xo, ex=aex.reshape(gt_.shape), gp=agap, sgn=sgn)
    tt = gt_[S]
    print(f"  arm {side}: {S.sum() * PX * PX:.1f} mm2 side-on, t {tt.min():.1f}..{tt.max():.1f}, thickness median "
          f"{np.median(aex.reshape(gt_.shape)[S]):.2f}, gap to the head median {np.median(agap[S][np.isfinite(agap[S])]):.2f}; "
          f"fused over {fillA.sum() / max(1, S.sum()) * 100:.0f} % of its length-area")
if dry:
    sys.exit(0)
# ---- voxel fill in the pair's frame (x along r, y along up, t along d from p0)
_ys, _xs = np.nonzero(Mw)
ext = [gx[_ys, _xs].min() - 1, gx[_ys, _xs].max() + 1, gy[_ys, _xs].min() - 1, gy[_ys, _xs].max() + 1]
tmax = max(float(np.nanmax(np.where(fillF, beh_t, -np.inf))), float(np.nanmax(np.where(Mw, tb_e, -np.inf))) + DEEP) + 1.0
for s in arms.values():
    xs_ = s["xo"][s["fill"]]
    if len(xs_):
        ext[0] = min(ext[0], -s["xo"][s["fill"]].max() - 1) if s["sgn"] < 0 else ext[0]
        ext[1] = max(ext[1], s["xo"][s["fill"]].max() + 1) if s["sgn"] > 0 else ext[1]
        ext[2] = min(ext[2], s["Y"][s["fill"].any(1)].min() - 1)
        ext[3] = max(ext[3], s["Y"][s["fill"].any(1)].max() + 1)
        tmax = max(tmax, s["T"][s["fill"].any(0)].max() + 1)
tmin = float(np.min(tf_e[Mw])) - 1.0
GX = np.arange(ext[0], ext[1], VX)
GY = np.arange(ext[2], ext[3], VX)
GT = np.arange(tmin, tmax, VX)
print(f"  grid {len(GX)} x {len(GY)} x {len(GT)}")
fill = np.zeros((len(GX), len(GY), len(GT)), bool)
# front: columns
col = np.clip(np.round((GX + HW) / PX - 0.5).astype(int), 0, W - 1)
row = np.clip(np.round((HHH - GY) / PX - 0.5).astype(int), 0, Hh - 1)
CC, RR = np.meshgrid(col, row, indexing="ij")
G3 = GT[None, None, :]
mw = Mw[RR, CC]
front = np.where(M, tf_e + 0.05, tf_e)[RR, CC]                # widened ring: flush with the rim front
fill |= mw[:, :, None] & (G3 >= front[:, :, None]) & (G3 <= tb_e[RR, CC][:, :, None])
fF = fillF[RR, CC]
lo = (tb_e - OVER)[RR, CC]
hi = (beh_t + SINK)[RR, CC]
fill |= fF[:, :, None] & (G3 >= lo[:, :, None]) & (G3 <= hi[:, :, None])
freeR = (Mw & ~fillF & inset)[RR, CC]
hi2 = np.minimum(tb_e + DEEP, np.where(np.isfinite(beh_t), beh_t - 0.15, np.inf))[RR, CC]
fill |= freeR[:, :, None] & (G3 >= lo[:, :, None]) & (G3 <= hi2[:, :, None])
for s in arms.values():
    ci = np.clip(np.round((GT - s["T"][0]) / PX).astype(int), 0, len(s["T"]) - 1)
    ri = np.clip(np.round((s["Y"][0] - GY) / PX).astype(int), 0, len(s["Y"]) - 1)
    inb = ((GY <= s["Y"][0]) & (GY >= s["Y"][-1]))[:, None] & ((GT >= s["T"][0]) & (GT <= s["T"][-1]))[None, :]
    R2, C2 = np.meshgrid(ri, ci, indexing="ij")
    fa = s["fill"][R2, C2] & inb
    xin = (s["xo"] - s["ex"])[R2, C2]                       # |x| of the arm's inner face
    xh = (s["xo"] - s["ex"] - s["gp"])[R2, C2]              # |x| of the head surface
    ax_ = s["sgn"] * GX[:, None, None]
    fill |= fa[None] & (ax_ <= (xin + OVER)[None]) & (ax_ >= (xh - SINK)[None])
    sa = s["S"][R2, C2] & inb
    xlim = np.where(np.isfinite(xh), xh + 0.15, -np.inf)
    xthick = (s["xo"] - np.maximum(s["ex"], ARM_MIN))[R2, C2]   # inner face of an arm ARM_MIN thick
    fill |= sa[None] & (ax_ <= (xin + OVER)[None]) & (ax_ >= np.maximum(xthick, xlim)[None])
# nothing the arms add may show through a lens (the boy's wide arm join ran a bar across each eye, 2026-12-02)
_inlens = ndimage.binary_dilation(lens, iterations=2)[RR, CC]
_before = int(fill.sum())
fill &= ~_inlens[:, :, None]
if _before - int(fill.sum()):
    print(f"  removed {(_before - int(fill.sum())) * VX ** 3:.2f} mm3 of arm join that would show through a lens")
fill = ndimage.binary_closing(fill, iterations=1) | fill
from skimage import measure  # noqa: E402
fld = ndimage.gaussian_filter(np.pad(fill, 2).astype(np.float32), 0.7)
vv, ff, _, _ = measure.marching_cubes(fld, 0.5, spacing=(VX, VX, VX))
vv = vv - 2 * VX + np.array([GX[0], GY[0], GT[0]])
Wv = p0[None] + vv[:, :1] * r + vv[:, 1:2] * up + vv[:, 2:3] * d
from scipy import sparse  # noqa: E402
_n = len(Wv)
_i = np.r_[ff[:, 0], ff[:, 1], ff[:, 2], ff[:, 1], ff[:, 2], ff[:, 0]]
_j = np.r_[ff[:, 1], ff[:, 2], ff[:, 0], ff[:, 0], ff[:, 1], ff[:, 2]]
_A = sparse.csr_matrix((np.ones(len(_i)), (_i, _j)), shape=(_n, _n))
_A.data[:] = 1.0
_deg = np.asarray(_A.sum(1)).ravel()
for _ in range(6):                                            # Taubin: smooth the voxel steps, keep the volume
    for _lam in (0.5, -0.53):
        Wv = Wv + _lam * (_A @ Wv / _deg[:, None] - Wv)
e1 = Wv[ff[:, 1]] - Wv[ff[:, 0]]
e2 = Wv[ff[:, 2]] - Wv[ff[:, 0]]
if np.einsum("ij,ij->i", Wv[ff[:, 0]], np.cross(e1, e2)).sum() < 0:
    ff = ff[:, ::-1]
import manifold3d as mf  # noqa: E402
# face_id given explicitly: as_original() renumbers faces on a big mesh (merges coplanar groups), which scrambled
# every colour on the first try
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                            face_id=np.arange(len(F), dtype=np.uint32)))
if model.status() != mf.Error.NoError:
    raise SystemExit(f"part is not a valid manifold: {model.status()}")
fm = mf.Manifold(mf.Mesh(vert_properties=Wv.astype(np.float32), tri_verts=ff.astype(np.uint32))).as_original()
if fm.status() != mf.Error.NoError:
    raise SystemExit(f"fill is not a valid manifold: {fm.status()}")
out = model + fm
parts = out.decompose()
vols = sorted([p.volume() for p in parts], reverse=True)
if len(parts) > 1:
    print(f"  union has {len(parts)} bodies; keeping the largest ({vols[0]:.0f} mm3), dropping loose fill bits "
          f"{[round(v, 3) for v in vols[1:8]]}{' ...' if len(vols) > 8 else ''} mm3")
    out = max(parts, key=lambda p: p.volume())
mg = out.to_mesh()
V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64)
F2 = np.asarray(mg.tri_verts).astype(np.int64)
run_idx, run_oid, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
tri_run = np.searchsorted(run_idx[1:], np.arange(len(F2)) * 3, side="right")
from_model = run_oid[tri_run] != fm.original_id()
L2 = np.full(len(F2), FL, dtype=z["l"].dtype)
L2[from_model] = L[fid[from_model]]
print(f"  fill {fill.sum() * VX ** 3:.1f} mm3; union {len(F):,} -> {len(F2):,} faces ({int((~from_model).sum()):,} new, "
      f"frame colour); volume {model.volume():.0f} -> {out.volume():.0f} mm3; bodies {len(out.decompose())}; "
      f"{time.time() - t0:.0f} s")
nf = len(F)
o = {"v": V2, "f": F2.astype(z["f"].dtype), "l": L2}
for k, v in z.items():
    if k in ("v", "f", "l") or not hasattr(v, "__len__") or len(v) != nf:
        continue
    a = np.zeros(len(F2), dtype=v.dtype) if v.dtype == bool else np.full(len(F2), -1, dtype=v.dtype)
    a[from_model] = v[fid[from_model]]
    o[k] = a
if not bak.exists():
    bak.parent.mkdir(exist_ok=True)
    shutil.copy2(src, bak)
np.savez(src, **o)
np.savez(H / f"fill_{name}.npz", v=Wv.astype(np.float32), f=ff.astype(np.int32), fwd=fwd, r=r, up=up, p0=p0)
print(f"  wrote {src} (original kept at {bak})")
