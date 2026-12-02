"""Layer simulation of the glasses region: islands (mid-air starts) and overhangs beyond Orca's 30 deg threshold."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.csgraph import connected_components
H = Path(r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
sys.path.insert(0, str(H))
import raycam
name, FL = sys.argv[1], int(sys.argv[2]); src = Path(sys.argv[3]) if len(sys.argv) > 3 else H.parent / "parts" / f"{name}.npz"
z = np.load(src); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
sc = raycam.scene_of(V, F)
c = V[F].mean(1); top = V[:, 2].max(); head = c[:, 2] > top - 45
gsel = np.flatnonzero(head & (L == FL)); Fg = F[gsel]
e = np.r_[Fg[:, [0, 1]], Fg[:, [1, 2]]]; nv = len(V)
_, vlab = connected_components(sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)), directed=False)
flab = vlab[Fg[:, 0]]
nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(nrm, axis=1) / 2
G = np.zeros(len(F), bool); G[gsel[flab == np.bincount(flab, weights=ar[gsel]).argmax()]] = True
lo, hi = c[G].min(0) - 3, c[G].max(0) + 3
PX = 0.08
xs = np.arange(lo[0], hi[0], PX) + PX / 2; ys = np.arange(lo[1], hi[1], PX) + PX / 2
gx, gy = np.meshgrid(xs, ys, indexing="ij")
z0 = lo[2] - 8
org = np.c_[gx.ravel(), gy.ravel(), np.full(gx.size, z0)]
zk = np.arange(np.ceil((z0 + 0.1) / 0.2) * 0.2, hi[2], 0.2) - 0.1          # slice planes (layer tops at 0.2 k)
O = np.zeros((len(zk), gx.size), bool); GO = np.zeros_like(O)
cur = org.copy(); alive = np.ones(len(org), bool); inside = np.zeros(len(org), bool)
enter = np.full(len(org), -np.inf); eg = np.zeros(len(org), bool)
# start state: is z0 inside? count crossings below z0 with a downward ray parity
for it in range(60):
    idx = np.flatnonzero(alive)
    if not len(idx): break
    res = sc.run(cur[idx].astype(np.float32), np.repeat([[0, 0, 1.0]], len(idx), 0).astype(np.float32), output=1)
    hit = res["geomID"] >= 0
    t = res["tfar"].astype(float); p = res["primID"].astype(np.int64)
    zz = cur[idx, 2] + np.where(hit, t, 1e9)
    nz = nrm[np.maximum(p, 0), 2]
    for j in np.flatnonzero(hit):
        pass
    # vectorised: rays that hit a face going "in" (normal down) start an interval; "out" ends it
    ii = idx[hit]; zh = zz[hit]; pin = p[hit]; goin = nrm[pin, 2] < 0
    # close intervals
    cl = ii[~goin]; zc = zh[~goin]; gcl = G[pin[~goin]]
    for a, b_, gg, ge in zip(enter[cl], zc, gcl, eg[cl]):
        pass
    m = (zk[:, None] > enter[cl][None]) & (zk[:, None] < zc[None])
    O[:, cl] |= m
    GO[:, cl] |= m & (gcl | eg[cl])[None]
    op = ii[goin]; enter[op] = zh[goin]; eg[op] = G[pin[goin]]
    enter[cl] = np.inf
    cur[idx, 2] = zz + 1e-4
    alive[idx[~hit]] = False
    alive[idx[hit][zh > hi[2]]] = False
nx, ny = len(xs), len(ys)
O = O.reshape(len(zk), nx, ny); GO = GO.reshape(len(zk), nx, ny)
r = int(round(0.35 / PX)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; disk = xx ** 2 + yy ** 2 <= r * r
isl_pts, ov_pts = [], []
for k in range(1, len(zk)):
    if not GO[k].any(): continue
    lab, n = ndimage.label(O[k], np.ones((3, 3)))
    if n:
        ov = ndimage.sum(O[k - 1], lab, range(1, n + 1))
        for j in np.flatnonzero(ov == 0):
            comp = lab == j + 1
            if (comp & GO[k]).any():
                ij = np.argwhere(comp)
                isl_pts.append((zk[k], ij.shape[0] * PX * PX, xs[ij[:, 0]].mean(), ys[ij[:, 1]].mean()))
    sup = ndimage.binary_dilation(O[k - 1], disk)
    U = O[k] & ~sup & GO[k]
    if U.any():
        dist = ndimage.distance_transform_edt(~O[k - 1]) * PX
        for (i, j) in np.argwhere(U):
            ov_pts.append((xs[i], ys[j], zk[k], dist[i, j]))
ov = np.array(ov_pts)
print(f"{name}: glasses z {c[G,2].min():.1f}-{c[G,2].max():.1f}; islands touching the glasses: {len(isl_pts)}")
for s in isl_pts: print(f"   island z {s[0]:.1f}  {s[1]:.2f} mm2 at x {s[2]:.1f} y {s[3]:.1f}")
if len(ov):
    print(f"overhang pixels on glasses beyond 0.35 mm: {len(ov)} ({len(ov)*PX*PX:.1f} mm2); beyond 1 mm: {(ov[:,3]>1).sum()*PX*PX:.1f} mm2")
np.savez(sys.argv[4] if len(sys.argv) > 4 else "layersim.npz", ov=ov, isl=np.array(isl_pts))
