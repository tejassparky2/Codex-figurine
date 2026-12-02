"""PROTOTYPE (fable, 2026-12-02): flat "lintel" under each upper rim so the lens top prints as a BRIDGE with no support.
Under every upper rim, fill (frame colour) the air between the horizontal plane through the rim's bottom edge and the
rim / sloped join above it, from the rim front back to the face; also fills the slit between the rim lip and the join.
Nothing goes below the rim's bottom edge, so a level front view is unchanged.
usage: lintel70.py <name> <frame_label> <in part.npz> <out part.npz>   (never writes into the repo)"""
import sys, io, contextlib, time
import numpy as np
from scipy import ndimage
sys.path.insert(0, ".")
import frame_measure as fm
C = "C:/Users/tejas/Documents/figurines/projects/family_70th_birthday/color/"
VX, OVER, SINK, EDGE = 0.06, 0.25, 0.35, 1.3
name, FL, src, dst = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
t0 = time.time()
zf = np.load(C + f"glasses_fuse/fill_{name}.npz"); d = -zf["fwd"]; p0 = zf["p0"].astype(float)
with contextlib.redirect_stdout(io.StringIO()):
    g = fm.measure(name, C + f"parts_prefuse/{name}.npz", src, FL, p0, d, 30, 16)
r, up = g["r"], g["up"]
bv = np.array([-r[1], r[0], 0.0]); zv = np.array([0, 0, 1.0])
if bv @ g["d"] < 0: bv = -bv
M = g["Mt"] | g["M"]
lens = ndimage.binary_fill_holes(M) & ~M
ll, nl = ndimage.label(lens); ls = ndimage.sum(lens, ll, range(1, nl + 1)) * fm.PX ** 2
Z = dict(np.load(src)); V, F, L = Z["v"].astype(float), Z["f"].astype(np.int64), Z["l"].astype(np.int64)
sc = fm.raycam.scene_of(V, F)
nz = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[:, 2]


def up_hits(org, n=4):
    """successive hits of rays going straight up: list of (z, entering?, label), inf where none"""
    out, o = [], org.astype(np.float32).copy()
    dirs = np.repeat([[0, 0, 1.0]], len(o), 0).astype(np.float32)
    alive = np.ones(len(o), bool)
    for _ in range(n):
        res = sc.run(o, dirs, output=1)
        hit = (res["geomID"] >= 0) & alive
        pid = np.maximum(res["primID"], 0)
        zz = np.where(hit, o[:, 2] + res["tfar"], np.inf)
        out.append((zz, hit & (nz[pid] < 0), np.where(hit, L[pid], -1)))
        alive = hit
        o[:, 2] = np.where(hit, zz + 1e-3, o[:, 2])
    return out


fills = []
for i in np.flatnonzero(ls > 20) + 1:
    Lm = ll == i
    cols = np.flatnonzero(Lm.any(0)); rows = np.flatnonzero(Lm.any(1))
    xs_ = g["gx"][0, cols]; yc = g["gy"][rows, 0].mean(); ytop = g["gy"][rows, 0].max()
    S = np.arange(xs_.min() - 0.3, xs_.max() + 0.3, VX)
    B0 = yc * (up @ bv)
    B = np.arange(B0 - 5.0, B0 + 11.0, VX)
    zc = p0[2] + yc * up[2]; ztop = p0[2] + ytop * up[2]
    SS, BB = np.meshgrid(S, B, indexing="ij")
    base = p0[None] + SS.reshape(-1, 1) * r + BB.reshape(-1, 1) * bv; base[:, 2] = 0
    # pass 1: rim bottom per s
    o = base.copy(); o[:, 2] = zc + 1.0
    u1, ent, lab = up_hits(o, 1)[0]
    cand = (ent & (lab == FL) & (u1 > zc + 2.0) & (u1 < ztop + 3.0)).reshape(SS.shape)
    U1 = u1.reshape(SS.shape)
    has = cand.any(1)
    bfront = np.where(has, B[np.argmax(cand, 1)], np.inf)
    rimz = np.where(cand & (BB <= bfront[:, None] + 2.0), U1, np.inf).min(1)
    ok = np.isfinite(rimz)
    idx = ndimage.distance_transform_edt(~ok, return_distances=False, return_indices=True)[0]
    rimz = rimz[idx]; bfront = bfront[idx]
    k = int(EDGE / VX)
    zlin = ndimage.maximum_filter1d(rimz, 2 * k + 1, mode="nearest")
    zlin = np.maximum(ndimage.gaussian_filter1d(zlin, 0.3 / VX, mode="nearest"), zlin)
    # pass 2: from just under the plane
    o = base.copy(); o[:, 2] = np.repeat(zlin, len(B)) - 0.02
    h = up_hits(o, 3)
    (ua, ea, la), (ub, eb, lb), (uc, ec, lc) = h
    sh = SS.shape
    ua, ea, la, ub, uc, ec, lc = [a.reshape(sh) for a in (ua, ea, la, ub, uc, ec, lc)]
    behind = BB >= bfront[:, None] - 0.05
    col_ok = ea & behind & ok[:, None] & (ua - zlin[:, None] < 4.0)
    # stop at the face: once a column starts inside the solid, nothing further back
    blocked = np.maximum.accumulate((~ea) & behind & ((la != FL) | (BB > bfront[:, None] + 2.6)), axis=1)
    col_ok &= ~blocked
    GZ = np.arange(zlin.min() - 0.3, min(zlin.max() + 5.0, ztop + 6), VX)
    G3 = GZ[None, None, :]
    fill = col_ok[:, :, None] & (G3 >= zlin[:, None, None]) & (G3 <= (ua + OVER)[:, :, None]) & ((ua - zlin[:, None]) > 0.05)[:, :, None]
    slit = col_ok & ec & (lc == FL) & (uc - ub < 1.5)
    fill |= slit[:, :, None] & (G3 >= (ub - OVER)[:, :, None]) & (G3 <= (uc + OVER)[:, :, None])
    # sink the back edge into the face (only backwards), never below the plane or in front of the rim
    kb = int(np.ceil(SINK / VX))
    back = fill.copy()
    for j in range(1, kb + 1):
        back[:, j:, :] |= fill[:, :-j, :]
    fill = back & (G3 >= zlin[:, None, None])
    fill[~ok] = False
    area = col_ok.sum() * VX * VX
    depth = (col_ok.sum(1) * VX)[ok]
    print(f"  lens at s {S.min():.1f}..{S.max():.1f}: rim bottom z {rimz[ok].min():.2f}..{rimz[ok].max():.2f}, lintel "
          f"{area:.0f} mm2 plan, depth median {np.median(depth):.1f} max {depth.max():.1f} mm, {fill.sum() * VX ** 3:.1f} mm3; "
          f"slit filled in {slit.sum() * VX * VX:.1f} mm2")
    fills.append((fill, S, B, GZ))

from skimage import measure
import manifold3d as mf
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                            face_id=np.arange(len(F), dtype=np.uint32)))
assert model.status() == mf.Error.NoError, model.status()
out = model; fids = []
for fill, S, B, GZ in fills:
    fld = ndimage.gaussian_filter(np.pad(fill, 2).astype(np.float32), 0.6)
    vv, ff, _, _ = measure.marching_cubes(fld, 0.5, spacing=(VX, VX, VX))
    vv = vv - 2 * VX + np.array([S[0], B[0], GZ[0]])
    Wv = p0[None] * [1, 1, 0] + vv[:, :1] * r + vv[:, 1:2] * bv + vv[:, 2:3] * zv
    e1 = Wv[ff[:, 1]] - Wv[ff[:, 0]]; e2 = Wv[ff[:, 2]] - Wv[ff[:, 0]]
    if np.einsum("ij,ij->i", Wv[ff[:, 0]] - Wv.mean(0), np.cross(e1, e2)).sum() < 0:
        ff = ff[:, ::-1]
    m = mf.Manifold(mf.Mesh(vert_properties=Wv.astype(np.float32), tri_verts=ff.astype(np.uint32)))
    assert m.status() == mf.Error.NoError, m.status()
    big = max(m.decompose(), key=lambda p: p.volume()).as_original()
    fids.append(big.original_id()); out = out + big
parts = out.decompose()
if len(parts) > 1:
    print("  bodies after union:", sorted([round(p.volume(), 3) for p in parts], reverse=True)[:6])
    out = max(parts, key=lambda p: p.volume())
mg = out.to_mesh()
V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
run_idx, run_oid, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
tri_run = np.searchsorted(run_idx[1:], np.arange(len(F2)) * 3, side="right")
from_model = ~np.isin(run_oid[tri_run], fids)
L2 = np.full(len(F2), FL, dtype=Z["l"].dtype); L2[from_model] = L[fid[from_model]]
o = {"v": V2, "f": F2.astype(Z["f"].dtype), "l": L2}
for k_, v in Z.items():
    if k_ in ("v", "f", "l") or not hasattr(v, "__len__") or len(v) != len(F): continue
    a = np.zeros(len(F2), dtype=v.dtype) if v.dtype == bool else np.full(len(F2), -1, dtype=v.dtype)
    a[from_model] = v[fid[from_model]]; o[k_] = a
np.savez(dst, **o)
print(f"{name}: {len(F):,} -> {len(F2):,} faces ({int((~from_model).sum()):,} new); volume {model.volume():.1f} -> "
      f"{out.volume():.1f} mm3; bodies {len(out.decompose())}; {time.time() - t0:.0f} s -> {dst}")
