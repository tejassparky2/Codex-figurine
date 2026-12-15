"""tseg 5: HYBRID.  Shape + colours = r9b (union of r9bg_saint and r9bg_part1, our pot untouched), who-owns-what = the Tripo
segmentation, with two corrections: the brown seat block under the robe goes to the cobra part (he sits ON the seat), and
colour decides strays (black/brown -> cobra below z 105, skin/red -> saint).  Joint = one height field y = h(x,z): saint in
front, cobra behind, so the saint is pushed straight back (+y) onto the seat and the snake; slides by construction.
h: per 0.2 mm column (0.4 mm steps in y), cost = outer mm2 on the wrong part + small hidden-volume vote (nearest owner), 4-path smooth solve;
then smoothed and clamped 1.2 mm away from both outer surfaces where there is room (0.12 mm or the middle where not).
out: tsegh_{saint,cobra,pot}.npz + tseg_hybrid.json    usage: tseg_hybrid.py [LAMBDA=0.04]"""
import sys, json, time
import numpy as np, manifold3d as m3
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path[:0] = ["..", "../../../../../scripts"]; import meshops, pal
t0 = time.time(); LAM = float(sys.argv[1]) if len(sys.argv) > 1 else 0.04; GY = 0.4; GX = 0.2; G = np.array([GX, GY, GX]); rep = {"lambda": LAM, "G": G.tolist()}
A = np.load("../r9bg_saint.npz"); B = np.load("../r9bg_part1.npz"); na = len(A["f"])
def mk(v, f, fid): return m3.Manifold(m3.Mesh(vert_properties=np.array(v, np.float32, order="C"), tri_verts=np.array(f, np.uint32, order="C"), face_id=np.array(fid, np.uint32, order="C")))
Ma = mk(A["v"], A["f"], np.arange(na)); Mb = mk(B["v"], B["f"], na + np.arange(len(B["f"])))
IDS = [int(np.asarray(m.to_mesh().run_original_id)[0]) for m in (Ma, Mb)]
L0 = np.r_[A["l"], B["l"]].astype(np.int64); CAP0 = np.r_[A["cap"].astype(bool) | A["newcap"].astype(bool), B["cap"].astype(bool) | B["newcap"].astype(bool)]
U = Ma + Mb
def to_np(M):
    o = M.to_mesh(); v = np.asarray(o.vert_properties)[:, :3].astype(float); f = np.asarray(o.tri_verts).astype(np.int64)
    fid = np.asarray(o.face_id).astype(np.int64); ri = np.asarray(o.run_index).astype(np.int64); orig = np.repeat(np.asarray(o.run_original_id).astype(np.int64), np.diff(ri) // 3)
    fid[~np.isin(orig, IDS)] = -1; return v, f, fid
v, f, fid = to_np(U); c = v[f].mean(1); a = meshops.face_areas(v, f)
rep["union"] = {"volume": round(U.volume(), 1), "a_plus_b": round(Ma.volume() + Mb.volume(), 1), "old_glue_faces_left_mm2": round(float(a[CAP0[fid]].sum()), 2)}
l = L0[fid]
S = np.load("seg_raw.npz"); d, j = cKDTree(S["v"][S["f"].astype(np.int64)].mean(1)).query(c, workers=-1); tp = S["part"][j]   # 0 pot 1 saint 2 cobra
own = np.where(tp == 1, 1, np.where(tp == 2, 2, 0)); tri = own.copy()
own[(l == pal.BROWN)] = 2; own[(l == pal.BLACK) & (c[:, 2] < 105)] = 2; own[np.isin(l, [pal.SKIN, pal.RED])] = 1
own[(l == pal.RED) & (tp == 2) & (c[:, 1] > 8)] = 2                    # red strays on the REAR of the hip coils (z ~51): coil, Tripo agrees
own[CAP0[fid]] = 0; own[d > 1.0] = np.where(np.isin(own[d > 1.0], [1, 2]) & (l[d > 1.0] != pal.ORANGE), own[d > 1.0], 0)
rep["owner_mm2"] = {n: round(float(a[own == k].sum()), 1) for k, n in ((0, "free"), (1, "saint"), (2, "cobra"))}
rep["moved_from_tripo_mm2"] = {"saint>cobra": round(float(a[(tri == 1) & (own == 2)].sum()), 1), "cobra>saint": round(float(a[(tri == 2) & (own == 1)].sum()), 1)}
lo = v.min(0) - 3; hi = v.max(0) + 3; n = np.ceil((hi - lo) / G).astype(int) + 1
ix = np.rint((c - lo) / G).astype(int)
def bins(m):                                                            # area of each face spread on 4 points (triangles ~0.25 mm)
    o = np.zeros(int(np.prod(n)), np.float32)
    for k in range(4):
        q = c[m] if k == 3 else (c[m] + v[f[m, k]]) / 2
        o += np.bincount(np.ravel_multi_index(np.rint((q - lo) / G).astype(int).T, n), weights=a[m] / 4, minlength=len(o)).astype(np.float32)
    return o.reshape(n)
wt = np.where(np.isin(l, [pal.BROWN, pal.SKIN, pal.RED]), 30.0, 6.0); wt[(l == pal.BLACK)] = 30.0; wt[(l == pal.RED) & (own == 2)] = 6.0; a0 = a; a = a * wt      # outer faces weigh more where the colour decides
W = {k: bins(own == k) for k in (1, 2)}; a = a0
w1_, w2_ = (w[: n[0] // 2 * 2, :, : n[2] // 2 * 2].reshape(n[0] // 2, 2, n[1], n[2] // 2, 2).sum((1, 4)) for w in (W[1], W[2]))   # owner vote at 0.4 mm
seed = np.where(w1_ > w2_, 1, 0) + np.where((w2_ >= w1_) & (w2_ > 0), 2, 0)
near = ndimage.distance_transform_edt(seed == 0, return_distances=False, return_indices=True); vor = seed[tuple(near)].astype(np.int8); del near
vor = np.pad(np.repeat(np.repeat(vor, 2, 0), 2, 2), ((0, n[0] % 2), (0, 0), (0, n[2] % 2)), mode="edge")
occ = np.zeros(n, bool); M1 = np.zeros(n, np.int16)                       # inside test by y-ray parity through the column centres
import trimesh
tm = trimesh.Trimesh(v, f, process=False); gx = lo[0] + GX * np.arange(n[0]) + 0.0131; gz = lo[2] + GX * np.arange(n[2]) + 0.0173
O = np.stack(np.meshgrid(gx, [lo[1] - 1], gz, indexing="ij"), -1).reshape(-1, 3)
loc, ri, ti = tm.ray.intersects_location(O, np.tile([0.0, 1.0, 0.0], (len(O), 1)), multiple_hits=True)
yi = np.clip(np.ceil((loc[:, 1] - lo[1]) / GY).astype(int), 0, n[1] - 1); np.add.at(M1, (ri // n[2], yi, ri % n[2]), 1); occ = np.cumsum(M1, 1) % 2 == 1
HV = 0.001                                                              # mm2 per hidden voxel: small next to outer area
w1 = W[1] + np.float32(HV) * (occ & (vor == 1)); w2 = W[2] + np.float32(HV) * (occ & (vor == 2)); del occ, M1, vor, W
c2 = np.concatenate([np.zeros((n[0], 1, n[2]), np.float32), np.cumsum(w2, 1)], 1); c1 = np.concatenate([np.zeros((n[0], 1, n[2]), np.float32), np.cumsum(w1, 1)], 1); c1 = c1[:, -1:, :] - c1
del w1, w2; E = np.ascontiguousarray(np.moveaxis(c2 + c1, 1, 2)); del c1, c2                       # cost[x, z, h]; cobra in front of h + saint behind h
E -= E.min(2, keepdims=True); K = E.shape[2]
def rel(m):                                                             # min over h' of m(h') + LAM*|h-h'|, truncated
    m = m.copy()
    for k in range(1, K): m[:, k] = np.minimum(m[:, k], m[:, k - 1] + LAM * GY)
    for k in range(K - 2, -1, -1): m[:, k] = np.minimum(m[:, k], m[:, k + 1] + LAM * GY)
    return np.minimum(m, m.min(1, keepdims=True) + LAM * 8.0)
T = np.zeros_like(E)
for ax, rev in ((0, 0), (0, 1), (1, 0), (1, 1)):
    Q = np.moveaxis(E, ax, 0); Q = Q[::-1] if rev else Q; D = np.empty_like(Q); D[0] = Q[0]
    for i in range(1, len(Q)): r = rel(D[i - 1]); D[i] = Q[i] + r - r.min(1, keepdims=True)
    D = D[::-1] if rev else D; T += np.moveaxis(D, 0, ax)
hk = T.argmin(2); del T, E; h = lo[1] + GY * (hk - 0.5); rep["sec_solve"] = round(time.time() - t0, 1)
# clamp interval from the outer faces each column really keeps
Sm = np.full((n[0], n[2]), -1e3); Pm = np.full((n[0], n[2]), 1e3); hc = h[ix[:, 0], ix[:, 2]]
s = (own == 1) & (c[:, 1] < hc); np.maximum.at(Sm, (ix[s, 0], ix[s, 2]), c[s, 1]); s = (own == 2) & (c[:, 1] >= hc); np.minimum.at(Pm, (ix[s, 0], ix[s, 2]), c[s, 1])
fr = (Sm < -900) & (Pm > 900)                                          # columns without faces take their neighbours' limits
Sm = np.where(fr, ndimage.maximum_filter(Sm, 3), Sm); Pm = np.where(fr, ndimage.minimum_filter(Pm, 3), Pm)
Sd = ndimage.maximum_filter(Sm, 3); Pd = ndimage.minimum_filter(Pm, 3); ok2 = Pd > Sd + 0.3; Sm = np.where(ok2, Sd, Sm); Pm = np.where(ok2, Pd, Pm); gap = Pm - Sm; dl = np.clip(gap / 2, 0.0, 1.2); lo_ = np.where(gap > 0, Sm + dl, -1e3); hi_ = np.where(gap > 0, Pm - dl, 1e3)
bad = gap <= 0; lo_[bad] = hi_[bad] = h[bad]
h = np.clip(h, lo_, hi_)
for _ in range(40): h = np.clip(ndimage.gaussian_filter(h, 1.0), lo_, hi_)
np.save("tseg_h.npy", h); rep["columns_no_room"] = int(bad.sum())
nx, nz = n[0], n[2]; gx = lo[0] + GX * np.arange(nx); gz = lo[2] + GX * np.arange(nz); XX, ZZ = np.meshgrid(gx, gz, indexing="ij"); id_ = np.arange(nx * nz).reshape(nx, nz)
top = np.stack([XX, h, ZZ], -1).reshape(-1, 3); bot = np.stack([XX, np.full_like(h, -90.0), ZZ], -1).reshape(-1, 3)
p, q, r, s_ = id_[:-1, :-1].ravel(), id_[1:, :-1].ravel(), id_[1:, 1:].ravel(), id_[:-1, 1:].ravel()
tf = np.r_[np.c_[p, r, q], np.c_[p, s_, r]]; nb = nx * nz; bf = tf[:, ::-1] + nb
e = np.r_[tf[:, [0, 1]], tf[:, [1, 2]], tf[:, [2, 0]]]; key = e[:, 0] * nb + e[:, 1]; rk = e[:, 1] * nb + e[:, 0]; be = e[~np.isin(key, rk)]
sd = np.r_[np.c_[be[:, 1], be[:, 0], be[:, 0] + nb], np.c_[be[:, 1], be[:, 0] + nb, be[:, 1] + nb]]
def solid(ff): return m3.Manifold(m3.Mesh(vert_properties=np.array(np.r_[top, bot], np.float32, order="C"), tri_verts=np.array(ff, np.uint32, order="C")))
ff = np.r_[tf, bf, sd]; Rs = solid(ff)
if Rs.volume() < 0: Rs = solid(ff[:, ::-1])
rep["Rs_status"] = str(Rs.status()); ps_ = sorted((U ^ Rs).decompose(), key=lambda m: -m.volume()); qs_ = sorted((U - Rs).decompose(), key=lambda m: -m.volume())
big = lambda q: [m for m in q[1:] if m.volume() > 0.02]
Ms, Mc = ps_[0], qs_[0]; rep["islands_given_to_the_other_part_mm3"] = {"saint>cobra": [round(m.volume(), 2) for m in big(ps_)], "cobra>saint": [round(m.volume(), 2) for m in big(qs_)]}
for m in big(ps_): Mc = Mc + m
for m in big(qs_): Ms = Ms + m
parts = {"saint": Ms, "cobra": Mc}
KEEP = {"saint": [pal.SKIN, pal.ORANGE, pal.RED, pal.WHITE], "cobra": [pal.BLACK, pal.BROWN]}
for nm, M in parts.items():
    ps = sorted(M.decompose(), key=lambda m: -m.volume()); M = ps[0]; loose = [m for m in ps[1:] if m.volume() > 0.02]
    vv, f2, fi = to_np(M); cap = (fi < 0); cap[~cap] = CAP0[fi[~cap]]; ll = np.full(len(f2), KEEP[nm][0]); ll[fi >= 0] = L0[fi[fi >= 0]]; cc = vv[f2].mean(1); aa = meshops.face_areas(vv, f2)
    src = ~cap & np.isin(ll, KEEP[nm]); ll[cap] = ll[src][cKDTree(cc[src]).query(cc[cap], workers=-1)[1]]
    o_ = ~cap; rep[nm] = {"faces": len(f2), "volume": round(M.volume(), 1), "loose_bodies": [[round(m.volume(), 2), np.round(np.asarray(m.to_mesh().vert_properties)[:, :3].mean(0), 1).tolist()] for m in loose[:12]], "n_loose": len(loose),
        "outer_mm2": round(float(aa[o_].sum()), 1), "glue_mm2": round(float(aa[cap].sum()), 1), "outer_colours_mm2": {pal.NAMES[k]: round(float(aa[o_ & (ll == k)].sum()), 1) for k in np.unique(ll[o_])}, "topology": meshops.topology(f2, len(vv))}
    np.savez(f"tsegh_{nm}.npz", v=vv, f=f2.astype(np.int32), l=ll.astype(np.int8), cap=cap, newcap=cap.copy())
z = np.load("../r9bg_pot.npz"); np.savez("tsegh_pot.npz", **{k: z[k] for k in z.files})
rep["sec"] = round(time.time() - t0, 1); print(json.dumps(rep, indent=1)); json.dump(rep, open("tseg_hybrid.json", "w"), indent=1)
