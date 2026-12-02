"""Family 70th: make each pair of glasses SELF-SUPPORTING, so the slicer never puts a tree support on them (owner
2026-12-02: "is grandpa specs very strong to survive support and shipping?"; family #00025's glasses broke when the
supports were pulled off).

The fused glasses (fuse70.py) still had overhangs that start in mid-air or stick out flat: the arms' undersides, the
lower rims' undersides (the rim stands in front of the cheek), the hinge blocks.  Orca's tree supports touched them
(support_contacts.py: 394 interface moves on grandpa's frame).  This adds small 45-70 degree fins under every such
overhang, running from the frame's underside down and in to the head, so every layer of the frame rests on the layer
below.  The fins take the colour of the head surface they land on (hair or skin), so from the front and the side they
read as hair or cheek under the frame, never as extra frame.  They also tie the arms and lower rims to the head
(stronger in shipping).

Not finned: the top edge INSIDE each lens opening (a fin there would cover the eye).  That edge is a short arch the
printer bridges; support blockers painted on the glasses (paint_blockers70.py) keep the supports off it.

Steps (per part, alone):
  * glasses = the largest frame-coloured connected piece in the head (rims + fuse fill + arms);
  * seeds = its faces whose normal points down more than SEED_NZ (flatter than ~45 deg) and that have nothing within
    0.3 mm straight below;
  * per seed a fan of rays (azimuth +-60 deg around "towards the head axis", slope 50/60/70 deg below horizontal);
    the shortest one that hits the model within LMAX mm wins; a path whose front view falls inside a lens opening
    is not used;
  * fin = every path thickened to RHO mm (start set in by RHO so the fin's outer face is flush with the frame edge,
    end sunk 0.3 mm), meshed per cluster (marching cubes, Taubin), unioned with the part (manifold3d, explicit
    face_id), new faces coloured by the nearest skin/hair face, then a majority smoothing.
usage: python selfsupport70.py <name> <frame_label> [--dry]
       reads ../parts/<name>.npz (fused); the input is kept once as ../parts_preselfsupport/<name>.npz and every run
       starts from that copy.  Writes ../parts/<name>.npz, selfsupport_<name>.npz (fins, seeds) and a log line.
"""
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import raycam  # noqa: E402

SIM_PX = 0.08           # layer-simulation grid, mm
LMAX = 5.0               # longest fin path, mm (longer ones are reported and left)
RHO = 0.45               # fin half-thickness, mm
VX = 0.07                # fin voxel, mm
SINK = 0.3               # fin end goes this far into the head
SLOPES = (50.0, 60.0, 70.0)
AZ = np.radians(np.arange(-60, 61, 15))
SKIN, SILVER = 0, 4

name, FL = sys.argv[1], int(sys.argv[2])
dry = "--dry" in sys.argv
t0 = time.time()
src = H.parent / "parts" / f"{name}.npz"
bak = H.parent / "parts_preselfsupport" / f"{name}.npz"
z = dict(np.load(bak if bak.exists() else src))
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
sc = raycam.scene_of(V, F)
c = V[F].mean(1)
nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
ar = np.linalg.norm(nrm, axis=1) / 2
nrm /= 2 * ar[:, None] + 1e-12
top = V[:, 2].max()
head = c[:, 2] > top - 45


def cast(org, d):
    org = np.asarray(org, np.float32)
    d = np.asarray(d, np.float32)
    if d.ndim == 1:
        d = np.repeat(d[None], len(org), 0)
    res = sc.run(org, d, output=1)
    return res["geomID"] >= 0, res["tfar"].astype(float), res["primID"].astype(np.int64)


# ---- the glasses: largest frame-coloured connected piece in the head
gsel = np.flatnonzero(head & (L == FL))
Fg = F[gsel]
e = np.r_[Fg[:, [0, 1]], Fg[:, [1, 2]]]
nv = len(V)
_, vlab = connected_components(sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)), directed=False)
flab = vlab[Fg[:, 0]]
area_by = np.bincount(flab, weights=ar[gsel])
G = np.zeros(len(F), bool)
G[gsel[flab == area_by.argmax()]] = True
# brows and lashes that fuse70 joined to the frame are not glasses (they were their own pieces before the fuse):
# they keep ordinary supports and get no fins
pre = H.parent / "parts_prefuse" / f"{name}.npz"
if pre.exists():
    import layersim70 as _ls  # noqa: E402
    zp = np.load(pre)
    Vp, Fp, Lp = zp["v"].astype(float), zp["f"].astype(np.int64), zp["l"].astype(np.int64)
    Gp = _ls.glasses_mask(Vp, Fp, Lp, FL)
    cp = Vp[Fp].mean(1)
    other = (Lp == FL) & ~Gp & (cp[:, 2] > top - 45)
    dist_o, _ = cKDTree(cp[other]).query(c[G], distance_upper_bound=0.15)
    dist_g, _ = cKDTree(cp[Gp]).query(c[G], distance_upper_bound=0.15)
    brow = np.isfinite(dist_o) & ~(np.isfinite(dist_g) & (dist_g <= dist_o))
    gi = np.flatnonzero(G)
    G[gi[brow]] = False
    print(f"  {int(brow.sum()):,} faces of brows/lashes joined to the frame are not glasses ({ar[gi[brow]].sum():.0f} mm2)")
print(f"{name}: glasses {G.sum():,} faces, {ar[G].sum():.0f} mm2, z {c[G, 2].min():.1f}-{c[G, 2].max():.1f}")

# ---- the pair's frame (from fuse70) and the lens openings seen from the front
fz = np.load(H / f"fill_{name}.npz")
fwd, r, up = fz["fwd"].astype(float), fz["r"].astype(float), fz["up"].astype(float)
d = -fwd
PX = 0.05
cen = (c[G] * ar[G, None]).sum(0) / ar[G].sum()
HW, HHH = 32.0, 18.0
Wd, Hd = int(2 * HW / PX), int(2 * HHH / PX)
gx, gy = np.meshgrid((np.arange(Wd) + 0.5) * PX - HW, HHH - (np.arange(Hd) + 0.5) * PX)
org = cen[None] + gx.reshape(-1, 1) * r + gy.reshape(-1, 1) * up - d * 60
h1, t1, p1 = cast(org, d)
Mf = (h1 & G[np.maximum(p1, 0)]).reshape(Hd, Wd)
Mf = ndimage.binary_closing(Mf, iterations=2) | Mf
lab, nl = ndimage.label(Mf)
holes = ndimage.binary_fill_holes(Mf) & ~Mf
hl, nh = ndimage.label(holes)
hs = ndimage.sum(holes, hl, range(1, nh + 1)) * PX * PX
holes = np.isin(hl, 1 + np.flatnonzero(hs > 4.0))            # the two lens openings (small gaps are not lenses)
holes_in = ndimage.binary_erosion(holes, iterations=3)       # 0.15 mm in from the rim edge
print(f"  lens openings {[round(float(a), 1) for a in hs[hs > 4.0]]} mm2")


def in_lens(P):
    q = P - cen
    col = np.floor((q @ r + HW) / PX).astype(int)
    row = np.floor((HHH - q @ up) / PX).astype(int)
    ok = (col >= 0) & (col < Wd) & (row >= 0) & (row < Hd)
    out = np.zeros(len(P), bool)
    out[ok] = holes_in[row[ok], col[ok]]
    return out


# ---- seeds: where the slicer would put a support on the glasses (layersim70: overhang beyond Orca's 30 deg, or an
# island), at the bottom surface of each such pixel
import layersim70  # noqa: E402

S0 = layersim70.simulate(V, F, G, px=SIM_PX, sc=sc)
layersim70.report(S0, "  before: ")
kk, ii, jj = np.nonzero(S0["U"])
P0 = np.c_[S0["xs"][ii], S0["ys"][jj], S0["EZ"][kk, ii, jj]]
key = np.floor(P0 / 0.12).astype(np.int64)                # one seed per 0.12 mm cell
_, first = np.unique(key, axis=0, return_index=True)
P0 = P0[np.sort(first)]
seeds = np.arange(len(P0))
print(f"  {len(P0):,} seed points")

# head axis: the area-weighted centre of the skin + hair faces at the glasses' height
band = head & np.isin(L, [SKIN, SILVER]) & (np.abs(c[:, 2] - cen[2]) < 8)
axis = (c[band] * ar[band, None]).sum(0) / ar[band].sum()
hin = axis[None, :2] - P0[:, :2]
hin /= np.linalg.norm(hin, axis=1, keepdims=True) + 1e-12
best_t = np.full(len(seeds), np.inf)
best_d = np.zeros((len(seeds), 3))
for slope in SLOPES:
    s, cz = np.sin(np.radians(slope)), np.cos(np.radians(slope))
    for a in AZ:
        ca, sa = np.cos(a), np.sin(a)
        hx = hin[:, 0] * ca - hin[:, 1] * sa
        hy = hin[:, 0] * sa + hin[:, 1] * ca
        dd = np.c_[hx * cz, hy * cz, -np.full(len(seeds), s)]
        hit, t, _ = cast(P0 + dd * 0.03, dd)
        t = np.where(hit, t + 0.03, np.inf)
        t = np.where(t < LMAX, t, np.inf)
        # a path that would be seen through a lens is not used
        fin = np.isfinite(t)
        if fin.any():
            ix = np.flatnonzero(fin)
            vis = np.zeros(len(ix), bool)
            for f_ in (0.25, 0.5, 0.75, 1.0):
                vis |= in_lens(P0[ix] + dd[ix] * (t[ix] * f_)[:, None])
            t[ix[vis]] = np.inf
        better = t < best_t
        best_t[better] = t[better]
        best_d[better] = dd[better]
ok = np.isfinite(best_t)
print(f"  paths: {ok.sum():,} of {len(seeds):,}; not finned (no head within {LMAX} mm, or seen through a lens): "
      f"{(~ok).sum():,}")
if (~ok).any():
    bad = P0[~ok]
    bk = np.floor(bad / 2.0).astype(int)
    for u_, n_ in zip(*np.unique(bk, axis=0, return_counts=True)):
        q_ = bad[(bk == u_).all(1)]
        print(f"     not finned: {n_} points around x {q_[:, 0].mean():.1f} y {q_[:, 1].mean():.1f} z {q_[:, 2].mean():.1f}")
print(f"  path length median {np.median(best_t[ok]):.2f} mm, 95% {np.percentile(best_t[ok], 95):.2f}, "
      f"max {best_t[ok].max():.2f}")

# ---- fin solid: thick paths, set in by RHO at the start (flush with the frame edge), sunk SINK at the end
Ps, Ds, Ts = P0[ok], best_d[ok], best_t[ok]
hdir = Ds.copy()
hdir[:, 2] = 0
hdir /= np.linalg.norm(hdir, axis=1, keepdims=True) + 1e-12
start = Ps + hdir * RHO + [0, 0, RHO]
end = Ps + Ds * (Ts + SINK)[:, None]
seg = end - start
ln = np.linalg.norm(seg, axis=1)
n_s = np.maximum(2, np.ceil(ln / (VX * 0.5)).astype(int))
idx = np.repeat(np.arange(len(start)), n_s)
fr = np.concatenate([np.linspace(0, 1, k) for k in n_s])
pts = start[idx] + seg[idx] * fr[:, None]
# clusters on a 1 mm grid (26-connected): each meshed on its own small grid
ck = np.floor(pts / 1.0).astype(np.int64)
ck -= ck.min(0)
cg = np.zeros(ck.max(0) + 1, bool)
cg[tuple(ck.T)] = True
clab, ncl = ndimage.label(cg, np.ones((3, 3, 3)))
pcl = clab[tuple(ck.T)]
from skimage import measure  # noqa: E402

meshes_v, meshes_f, nvo = [], [], 0
R = int(np.ceil(RHO / VX))
bz, by, bx = np.mgrid[-R:R + 1, -R:R + 1, -R:R + 1]
ball = (bx ** 2 + by ** 2 + bz ** 2) * VX * VX <= RHO * RHO
fin_vol = 0.0
for k in range(1, ncl + 1):
    q = pts[pcl == k]
    lo = q.min(0) - RHO - 3 * VX
    hi = q.max(0) + RHO + 3 * VX
    shp = np.ceil((hi - lo) / VX).astype(int) + 1
    g = np.zeros(shp, bool)
    g[tuple(np.round((q - lo) / VX).astype(int).T)] = True
    g = ndimage.binary_dilation(g, ball)
    fin_vol += g.sum() * VX ** 3
    fld = ndimage.gaussian_filter(np.pad(g, 2).astype(np.float32), 0.7)
    vv, ff, _, _ = measure.marching_cubes(fld, 0.5, spacing=(VX, VX, VX))
    vv = vv - 2 * VX + lo
    meshes_v.append(vv)
    meshes_f.append(ff + nvo)
    nvo += len(vv)
Wv = np.vstack(meshes_v)
ff = np.vstack(meshes_f)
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
if np.einsum("ij,ij->i", Wv[ff[:, 0]] - Wv.mean(0), np.cross(e1, e2)).sum() < 0:
    ff = ff[:, ::-1]
print(f"  fins: {ncl} pieces, {fin_vol:.1f} mm3 (before the union), mesh {len(ff):,} faces")
np.savez(H / f"selfsupport_{name}.npz", v=Wv.astype(np.float32), f=ff.astype(np.int32), seeds=P0, ok=ok,
         start=start, end=end)
if dry:
    sys.exit(0)

import manifold3d as mf  # noqa: E402

model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                            face_id=np.arange(len(F), dtype=np.uint32)))
if model.status() != mf.Error.NoError:
    raise SystemExit(f"part is not a valid manifold: {model.status()}")
fm = mf.Manifold(mf.Mesh(vert_properties=Wv.astype(np.float32), tri_verts=ff.astype(np.uint32))).as_original()
if fm.status() != mf.Error.NoError:
    raise SystemExit(f"fins are not a valid manifold: {fm.status()}")
out = model + fm
parts = out.decompose()
if len(parts) > 1:
    vols = sorted([p.volume() for p in parts], reverse=True)
    print(f"  union has {len(parts)} bodies; keeping the largest, dropping {[round(v, 3) for v in vols[1:8]]} mm3")
    out = max(parts, key=lambda p: p.volume())
mg = out.to_mesh()
V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64)
F2 = np.asarray(mg.tri_verts).astype(np.int64)
run_idx, run_oid, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
tri_run = np.searchsorted(run_idx[1:], np.arange(len(F2)) * 3, side="right")
from_model = run_oid[tri_run] != fm.original_id()
# new faces: the colour of the nearest skin or hair face of the head
c2 = V2[F2].mean(1)
pool = np.flatnonzero(head & np.isin(L, [SKIN, SILVER]))
tree = cKDTree(c[pool])
newi = np.flatnonzero(~from_model)
_, nn = tree.query(c2[newi])
L2 = np.full(len(F2), FL, dtype=z["l"].dtype)
L2[from_model] = L[fid[from_model]]
L2[newi] = L[pool[nn]]
# majority smoothing of the new faces' colours (no ragged skin/hair edge on a fin)
e = np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]
fidx = np.tile(np.arange(len(F2)), 3)
ekey = np.sort(e, axis=1)
order = np.lexsort((ekey[:, 1], ekey[:, 0]))
ek = ekey[order]
same = np.all(ek[1:] == ek[:-1], axis=1)
fa, fb = fidx[order][:-1][same], fidx[order][1:][same]
isnew = ~from_model
for _ in range(4):
    votes = np.zeros((len(F2), 2))
    for a_, b_ in ((fa, fb), (fb, fa)):
        m = isnew[a_]
        np.add.at(votes, (a_[m], (L2[b_[m]] == SILVER).astype(int)), 1)
    flip = isnew & (votes.max(1) >= 2)
    L2[flip] = np.where(votes[flip, 1] > votes[flip, 0], SILVER, SKIN)
print(f"  union {len(F):,} -> {len(F2):,} faces ({len(newi):,} new: "
      f"{int((L2[newi] == SKIN).sum()):,} skin, {int((L2[newi] == SILVER).sum()):,} hair); "
      f"volume {model.volume():.0f} -> {out.volume():.0f} mm3; bodies {len(out.decompose())}; {time.time() - t0:.0f} s")
nf = len(F)
o = {"v": V2, "f": F2.astype(z["f"].dtype), "l": L2}
for k, v in z.items():
    if k in ("v", "f", "l") or not hasattr(v, "__len__") or len(v) != nf:
        continue
    a = np.zeros(len(F2), dtype=v.dtype) if v.dtype == bool else np.full(len(F2), -1, dtype=v.dtype)
    a[from_model] = v[fid[from_model]]
    o[k] = a
gl = np.zeros(len(F2), bool)                       # the glasses + fins: support blockers go here
gl[from_model] = G[fid[from_model]]
gl[newi] = True
o["glasses"] = gl
if not bak.exists():
    bak.parent.mkdir(exist_ok=True)
    shutil.copy2(src, bak)
np.savez(src, **o)
print(f"  wrote {src} (input kept at {bak})")
