"""m2: hair = signed height above a smooth fitted 'bald head'.
  radial function rho(direction) about a skull centre (head origin - 8 mm along the face normal + 3 mm up), fitted by
  a smoothing thin-plate RBF on the unit directions of SKIN vertices within 3 mm of the current hairline (forehead,
  temples, nape; the eye/brow zones excluded), h = rho - rho_fit.  The hairline = isocurve h = T (default 0.30 mm),
  one conforming cut, applied only in a +-CORR mm corridor round the current black|skin edge of the hair zone
  (never the eye zone, the brows (1.6 mm round the MediaPipe brow points), the glasses or other colours).
usage: m2_hairheight.py WHO [--inp npz] [--t 0.3] [--corr 1.2] [--smooth 5] [--out npz]"""
import sys, json, time, argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

ap = argparse.ArgumentParser()
ap.add_argument("who"); ap.add_argument("--inp"); ap.add_argument("--out")
ap.add_argument("--t", type=float, default=0.30); ap.add_argument("--corr", type=float, default=1.2)
ap.add_argument("--smooth", type=float, default=5.0)
ap.add_argument("--local", action="store_true", help="local quadric charts instead of one radial RBF")
ap.add_argument("--k", type=int, default=80)
a = ap.parse_args()
who = a.who
t0 = time.time()
d = C.load(a.inp or C.X / f"base/{who}.npz")
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
nv = len(V)
fx = C.fixed_mask(d, who)
ez = C.eye_zone(d, who, 2.6)
L3 = C.landmarks3d(who); B = L3[C.BROW_L + C.BROW_R]; B = B[np.isfinite(B).all(1)]
cen = V[F].mean(1)
nearb, _ = cKDTree(B).query(cen)
hz = ~fx & ~ez & (nearb > 1.6) & np.isin(L, [C.BLACK, C.SKIN])
o, r, u, n = C.frame(who)
cs = o - 8.0 * n + 3.0 * u
fa, fb, e = C.face_adj(F, nv)
bd = hz[fa] & hz[fb] & (L[fa] != L[fb])
mids = (V[e[bd, 0]] + V[e[bd, 1]]) / 2
skin_v = C.region_vertices(F, nv, L == C.SKIN) & ~C.region_vertices(F, nv, L != C.SKIN)
hz_v = C.region_vertices(F, nv, hz)
dv, _ = cKDTree(mids).query(V)
samp = np.flatnonzero(skin_v & hz_v & (dv < 3.0))
rng = np.random.default_rng(0)
if len(samp) > 5000:
    samp = rng.choice(samp, 5000, replace=False)
q = V - cs; rho = np.linalg.norm(q, axis=1); dirs = q / rho[:, None]
rbf = None if a.local else RBFInterpolator(dirs[samp], rho[samp], kernel="thin_plate_spline", smoothing=a.smooth)
near = np.flatnonzero(dv < a.corr + 0.6)
h = np.full(nv, np.nan)
if a.local:
    # local quadric charts: k nearest skin samples (all skin of the hair zone) -> PCA frame -> z = quadric(x, y)
    allskin = np.flatnonzero(skin_v & hz_v)
    tk = cKDTree(V[allskin])
    dd, jj = tk.query(V[near], k=a.k)
    P = V[allskin][jj]                                   # (m,k,3)
    m0 = P.mean(1)
    Q = P - m0[:, None]
    cov = np.einsum("mki,mkj->mij", Q, Q)
    w_, vec = np.linalg.eigh(cov)
    nrm = vec[:, :, 0]
    vnm = C.vertex_normals(V, F)[near]
    sg = np.sign((nrm * vnm).sum(1)); sg[sg == 0] = 1; nrm *= sg[:, None]
    ex = vec[:, :, 2]; ey = np.cross(nrm, ex)
    x = np.einsum("mki,mi->mk", Q, ex); y = np.einsum("mki,mi->mk", Q, ey); z = np.einsum("mki,mi->mk", Q, nrm)
    A = np.stack([x * x, x * y, y * y, x, y, np.ones_like(x)], 2)
    AtA = np.einsum("mki,mkj->mij", A, A) + 1e-6 * np.eye(6)[None]
    Atz = np.einsum("mki,mk->mi", A, z)
    co = np.linalg.solve(AtA, Atz[..., None])[..., 0]
    qv = V[near] - m0
    xv = (qv * ex).sum(1); yv = (qv * ey).sum(1); zv = (qv * nrm).sum(1)
    zf = (co * np.stack([xv * xv, xv * yv, yv * yv, xv, yv, np.ones_like(xv)], 1)).sum(1)
    h[near] = zv - zf
    rbf = None
else:
    h[near] = rho[near] - rbf(dirs[near])
# statistics: current hair vs skin faces next to the edge
hf = np.nanmean(h[F], 1)
dfc, _ = cKDTree(mids).query(cen)
nb = hz & (dfc < 0.6)
st = dict(hair_h_p10_50_90=np.round(np.nanpercentile(hf[nb & (L == C.BLACK)], [10, 50, 90]), 3).tolist(),
          skin_h_p10_50_90=np.round(np.nanpercentile(hf[nb & (L == C.SKIN)], [10, 50, 90]), 3).tolist(),
          samples=int(len(samp)), fit_resid_p90=None if rbf is None else round(float(np.percentile(np.abs(rho[samp] - rbf(dirs[samp])), 90)), 3))
corr = hz & (dfc < a.corr)
s = np.where(C.region_vertices(F, nv, corr) & np.isfinite(h), h - a.t, np.nan)
L0 = L.copy()
d2, ncut = C.split_by_field(d, s, C.BLACK, C.SKIN, corr)
d2, npr = C.prune_islands(d2, labels=(C.SKIN, C.BLACK), max_mm2=0.5, keep=C.fixed_mask(d2, who))
info = dict(local=a.local, t=a.t, corr=a.corr, smooth=a.smooth, stats=st, corridor_faces=int(corr.sum()), cut_faces=ncut,
            pruned=npr, faces=len(d2["f"]), runtime_s=round(time.time() - t0, 1))
out = Path(a.out) if a.out else C.X / f"m2_hairheight/{who}.npz"
C.save(out, d2)
json.dump(info, open(out.with_suffix(".json"), "w"), indent=1)
print(who, info)
