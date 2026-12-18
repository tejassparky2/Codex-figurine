"""seam_cover.py: a thin glue-on strip that hides a visible glue line on a split figurine (owner 2026-12-19, saree
couple: "make extra gold piece for front hand and extra white shirt for back hand"; earlier: mom's watch on the
family of 6). The strip follows the outside surface over the seam: clearance CLR above the surface, THK thick, WIDTH
wide centred on the seam line, kept only on the side you look at (--keep DIR: (p - centre).DIR > -SLACK), so it goes
on from that side and is glued (no snap).

  seam_cover.py OUT_PREFIX --parts a.npz b.npz --centre x,y,z --radius R --keep dx,dy,dz [--width 2.0 --thk 0.8
                --clr 0.10 --slack 0.5 --label 3 --grid 0.04]

Seam line = edges between glue-cap faces and outside faces of the FIRST part within R of the centre.
Writes OUT_PREFIX_world.npz (v, f, l: in the figure's frame, for renders) and OUT_PREFIX_print.npz (the seam loop's
normal turned to +Z and sat on z = 0: the strip prints as a low curved wall, no supports)."""
import argparse, numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--parts", nargs="+", required=True)
ap.add_argument("--centre", required=True); ap.add_argument("--radius", type=float, default=7)
ap.add_argument("--keep", required=True); ap.add_argument("--slack", type=float, default=0.5)
ap.add_argument("--width", type=float, default=2.0); ap.add_argument("--thk", type=float, default=0.8)
ap.add_argument("--clr", type=float, default=0.10); ap.add_argument("--label", type=int, default=3)
ap.add_argument("--grid", type=float, default=0.04); ap.add_argument("--seam-labels", default="")
ap.add_argument("--min-frac", type=float, default=1.0, help="also keep pieces with at least this fraction of the largest piece's faces")
a = ap.parse_args()
C = np.array([float(x) for x in a.centre.split(",")]); K = np.array([float(x) for x in a.keep.split(",")]); K /= np.linalg.norm(K)
G = a.grid; reach = a.width / 2 + a.thk + a.clr + 0.5

def seam_pts(z):
    V = z["v"].astype(float); F = z["f"].astype(np.int64); cap = z["cap"].astype(bool); l = z["l"].astype(int)
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(F)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, fid = e[o], fid[o]
    s = (e[1:] == e[:-1]).all(1); x0, x1 = fid[:-1][s], fid[1:][s]; x = cap[x0] != cap[x1]
    out = np.where(cap[x0[x]], x1[x], x0[x]); P = V[e[:-1][s][x]].mean(1)
    m = np.linalg.norm(P - C, axis=1) < a.radius
    if a.seam_labels: m &= np.isin(l[out], [int(t) for t in a.seam_labels.split(",")])
    return P[m]

Vs, Ns = [], []
for i, p in enumerate(a.parts):
    z = np.load(p)
    if i == 0: S = seam_pts(z)
    V = z["v"].astype(float); F = z["f"].astype(np.int64)[~z["cap"].astype(bool)]
    near = np.linalg.norm(V - C, axis=1) < a.radius + reach + 2
    F = F[near[F].all(1)]
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V); [np.add.at(N, F[:, k], fn) for k in range(3)]
    u = np.unique(F); Vs.append(V[u]); Ns.append(N[u] / np.maximum(np.linalg.norm(N[u], axis=1, keepdims=True), 1e-12))
SV = np.vstack(Vs); SN = np.vstack(Ns)
print(f"seam points {len(S)}, surface points {len(SV)}")
lo = S.min(0) - reach; hi = S.max(0) + reach; shape = np.ceil((hi - lo) / G).astype(int) + 1
print("grid", shape, f"{np.prod(shape) / 1e6:.0f} M voxels")
seam = np.zeros(shape, bool); ij = np.round((S - lo) / G).astype(int); seam[tuple(ij.T)] = True
dseam = ndi.distance_transform_edt(~seam) * G
band = dseam < a.width / 2 + 2 * G
idx = np.argwhere(band); P = lo + idx * G
d, k = cKDTree(SV).query(P, workers=-1)
sgn = np.einsum("ij,ij->i", P - SV[k], SN[k]) >= 0                  # outside the figure
dsurf = np.where(sgn, d, -d)
f = np.full(shape, -1.0, np.float32)
val = np.minimum.reduce([dsurf - a.clr, a.clr + a.thk - dsurf, a.width / 2 - dseam[band], (P - C) @ K + a.slack])
f[tuple(idx.T)] = val
f = ndi.gaussian_filter(f, 1.0)
v, fc, _, _ = marching_cubes(f, 0.0, spacing=(G, G, G)); v += lo; fc = fc[:, ::-1]
# keep the largest piece
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
m = coo_matrix((np.ones(fc.size), (np.repeat(np.arange(len(fc)), 3), fc.ravel())), shape=(len(fc), len(v))).tocsr()
nc, lab = connected_components(m @ m.T, directed=False); cnt = np.bincount(lab)
print('largest pieces (faces):', sorted(cnt)[::-1][:6]); fc = fc[cnt[lab] >= a.min_frac * cnt.max()]
u, inv = np.unique(fc, return_inverse=True); v = v[u]; fc = inv.reshape(-1, 3)
vol = np.einsum("ij,ij->i", v[fc[:, 0]], np.cross(v[fc[:, 1]], v[fc[:, 2]])).sum() / 6
if vol < 0: fc = fc[:, ::-1]; vol = -vol
print(f"pieces {nc}, kept {len(fc)} faces, volume {vol:.2f} mm3")
L = np.full(len(fc), a.label, np.int16)
np.savez(a.out + "_world.npz", v=v, f=fc, l=L)
# print frame: seam loop normal -> +Z (sign: towards the keep side's up), sat on z = 0
c = S.mean(0); _, sv, vt = np.linalg.svd(S - c); n = vt[2]
if n[2] < 0: n = -n
zax = np.array([0, 0, 1.0]); ax = np.cross(n, zax); s = np.linalg.norm(ax); cth = n @ zax
if s < 1e-9: Rm = np.eye(3)
else:
    ax /= s; Kx = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); Rm = np.eye(3) + s * Kx + (1 - cth) * Kx @ Kx
q = (v - c) @ Rm.T; q -= [q[:, 0].mean(), q[:, 1].mean(), q[:, 2].min()]
np.savez(a.out + "_print.npz", v=q, f=fc, l=L)
e = q.max(0) - q.min(0); print(f"print size {e[0]:.2f} x {e[1]:.2f} x {e[2]:.2f} mm, seam loop normal {n.round(3)}")
# fit check: figure surface points inside the strip
from matplotlib.path import Path as _P
dd, _ = cKDTree(v).query(SV, workers=-1); print(f"closest figure surface point to the strip: {dd.min():.3f} mm")
