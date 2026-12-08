"""color_r1b b2 (coordinator review of beard_clay_v2.png), on the b1 output:
 1. soul patch clay read as crumpled noise -> Taubin-smooth the patch vertices (sd < +0.15 mm, 40 iterations), then
    carve gentle vertical grooves like the goatee strands (0.05 mm x cos(2 pi a / 0.5 mm), smoothstep 0.4 mm from the
    patch edge) along the smoothed normal, then 4 light Taubin passes;
 2. ledge at the OLD goatee top (b1 kept the strand strip, flattened above): Taubin 30 iterations on the vertices
    within 0.6 mm of the old goatee top (per column, from color_r1/turned/final_g.npz) inside |a| <= 7.4;
 3. stray black: black faces of the dad in the chin/jaw zone that face sideways (normal . en < 0.35) with |a| > 6 ->
    skin (the thin side strips at yaw +60 / -90), and every black piece in the zone other than the beard piece -> skin
    (the specks lower left at yaw 0); then C5 csmooth sigma 0.3 on the zone black|skin chain.
usage: b2_beard_fix.py b1.npz final_g.npz out.npz"""
import sys, json, time
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
sys.path.insert(1, "projects/couple_gown_sherwani/color_r7"); sys.path.insert(2, "scripts")
import numpy as np, job, ffcam, csmooth, meshops
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components

t0 = time.time()
z = dict(np.load(sys.argv[1])); z0 = np.load(sys.argv[2])
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
toI = lambda X: X @ Rz.T + np.array([0, 0, 1.0])          # noqa
fromI = lambda X: (X - np.array([0, 0, 1.0])) @ Rz         # noqa
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); nf0 = len(F)
P = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
o, eu, ev, en, _ = ffcam.frame("person1")
X = toI(V); qv = X - o; va, vb = qv @ eu, qv @ ev
# patch signed distance (same design as b1)
PPM = 40; A0, A1, B0, B1 = -16.5, 16.5, -30.5, -14.0
Wd, Hd = int((A1 - A0) * PPM), int((B1 - B0) * PPM)
AA, BB = np.meshgrid(A0 + (np.arange(Wd) + 0.5) / PPM, B1 - (np.arange(Hd) + 0.5) / PPM)
TOP = -16.05
wk_b = np.array([-20.3, -19.9, -19.5, -19.1, -18.6, -17.9, -17.3, -16.6, TOP])
wk_w = np.array([5.2, 4.0, 2.8, 1.8, 1.25, 1.05, 1.5, 2.1, 2.4])
patch = (BB <= TOP) & (BB >= -20.3) & (np.abs(AA) <= np.interp(BB, wk_b, wk_w))
patch = ndi.gaussian_filter(patch.astype(float), 0.2 * PPM) > 0.5
sdP = (ndi.distance_transform_edt(~patch) - ndi.distance_transform_edt(patch)) / PPM


def sd_at(a, b):
    x = np.clip(((a - A0) * PPM).astype(int), 0, Wd - 1); y = np.clip(((B1 - b) * PPM).astype(int), 0, Hd - 1)
    return np.where((a > A0) & (a < A1) & (b > B0) & (b < B1), sdP[y, x], 9.0)


dadf = (P == 0) & np.isin(L, [job.SKIN, job.BLACK])
vdad = np.zeros(len(V), bool); vdad[F[dadf].ravel()] = True
vbad = np.zeros(len(V), bool); vbad[F[~dadf].ravel()] = True
vprot = np.zeros(len(V), bool); vprot[F[prot].ravel()] = True
okv = vdad & ~vbad & ~vprot & (np.linalg.norm(qv, axis=1) < 38)
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]])
Adj = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(V), len(V))).tocsr(); Adj.data[:] = 1
Wm = diags(1 / np.maximum(np.asarray(Adj.sum(1)).ravel(), 1)) @ Adj


def taubin(X, idx, n):
    for _ in range(n):
        for lam in (0.6, -0.62):
            M = Wm @ X
            X[idx] += lam * (M[idx] - X[idx])
    return X


def vnormals(X):
    fn = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
    vn = np.zeros_like(X)
    for k in range(3):
        np.add.at(vn, F[:, k], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)


X0 = X.copy()
# 1. patch: smooth, then grooves
sd = sd_at(va, vb)
pidx = np.flatnonzero(okv & (sd < 0.15) & (vb < TOP + 0.1))
X = taubin(X, pidx, 40)
vn = vnormals(X)
inner = np.clip(-sd / 0.4, 0, 1); inner = inner * inner * (3 - 2 * inner)
gro = 0.05 * np.cos(2 * np.pi * va / 0.5) * inner
gidx = np.flatnonzero(okv & (sd < 0) & (vb < TOP) & ((vn @ en) > 0.3))
X[gidx] += vn[gidx] * gro[gidx, None]
X = taubin(X, pidx, 4)
# 2. ledge at the old goatee top
c0 = toI(z0["v"].astype(float))[z0["f"].astype(np.int64)].mean(1); q0 = c0 - o; a0_, b0_ = q0 @ eu, q0 @ ev
old = (z0["l"] == job.BLACK) & (z0["person"] == 0) & (np.abs(a0_) < 8) & (b0_ < -17.8) & (b0_ > -27) & (np.linalg.norm(q0, axis=1) < 32)
col = np.full(Wd, np.nan); xs = np.clip(((a0_[old] - A0) * PPM).astype(int), 0, Wd - 1)
tmp = np.full(Wd, -99.0); np.maximum.at(tmp, xs, b0_[old]); col = np.where(tmp > -99, tmp, np.nan)
col = np.interp(np.arange(Wd), np.flatnonzero(np.isfinite(col)), col[np.isfinite(col)])
col = ndi.gaussian_filter1d(col, 0.5 * PPM)
xv = np.clip(((va - A0) * PPM).astype(int), 0, Wd - 1)
lidx = np.flatnonzero(okv & (np.abs(va) <= 7.4) & (np.abs(vb - col[xv]) < 0.6) & (sd > 0.2))
X = taubin(X, lidx, 30)
mv = np.linalg.norm(X - X0, axis=1)
# 3. stray black
fnF = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
Ar = 0.5 * np.linalg.norm(fnF, axis=1); nF = fnF / np.maximum(2 * Ar[:, None], 1e-12)
c = X[F].mean(1); qf = c - o; ca, cb = qf @ eu, qf @ ev
zonef = (P == 0) & (np.linalg.norm(qf, axis=1) < 38) & (cb < -15.9) & (cb > -30) & (np.abs(ca) < 16) & ~prot \
    & np.isin(L, [job.SKIN, job.BLACK])
xf = np.clip(((ca - A0) * PPM).astype(int), 0, Wd - 1)
side = zonef & (L == job.BLACK) & (np.abs(ca) > 6.0) & ((nF @ en) < 0.35) & (cb > col[xf] - 0.1)   # v2: only the strip fill above the OLD goatee top (v1 rule cut skin gaps into the goatee sides, beard_clay_v3.png)
L[side] = job.SKIN
fa, fb, _ = meshops.face_adjacency(F, len(V))
bl = zonef & (L == job.BLACK)
same = bl[fa] & bl[fb]
n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(nf0, nf0)), directed=False)
arc = np.bincount(comp[bl], Ar[bl], n)
main = np.argmax(arc)
stray = bl & (comp != main)
L[stray] = job.SKIN
info = {"patch_smooth_vertices": int(len(pidx)), "groove_vertices": int(len(gidx)), "ledge_vertices": int(len(lidx)),
        "move_mm_p99_max": np.percentile(mv[mv > 0], [99, 100]).round(3).tolist() if (mv > 0).any() else None,
        "side_black_to_skin_mm2": round(float(Ar[side].sum()), 3), "stray_pieces": int(len(np.unique(comp[stray]))),
        "stray_mm2": round(float(Ar[stray].sum()), 3)}
d = dict(v=fromI(X), f=F, l=L, cap=z["cap"].astype(bool) if "cap" in z else np.zeros(nf0, bool), protect=prot,
         src=np.arange(nf0))
d, inf = csmooth.smooth_line(d, zonef, job.BLACK, job.SKIN, sigma=0.3, min_len=2.0, name="dad_beard_b2", artefact=0.3,
                             speck=0.05)
info["csmooth"] = {k: v for k, v in inf.items() if k != "chains"}
src = d["src"]
for k in list(z):
    if k not in ("v", "f", "l", "protect", "cap") and np.ndim(z[k]) >= 1 and len(z[k]) == nf0:
        z[k] = z[k][src]
z.update(v=d["v"].astype(np.float32), f=d["f"].astype(np.int32), l=d["l"].astype(np.uint8), protect=d["protect"])
if "cap" in z:
    z["cap"] = d["cap"]
np.savez(sys.argv[3], **z)
info["faces"] = int(len(d["f"])); info["seconds"] = round(time.time() - t0, 1)
print(json.dumps(info, default=str))
json.dump(info, open(sys.argv[3].replace(".npz", ".json"), "w"), indent=1, default=str)
