"""Hidden gold joins from each dangling earring to the neck/jaw behind it (S3: fuse, no free span), couple green saree
v8 bride, 2026-12-14 (owner: "everything very strong survive shipping and support removal").

Why: the sliced fragile gate on the FIT READY (owner settings) found both earrings hanging on a stem of 0.76-0.81 mm2
(free span 1.1-2.1 mm) with only 33-71 % of the tree-support touches on joined material: pulling those supports off
levers the disc on the thin stem.  The disc hangs 0.4-1.0 mm off the skin.

How: voxels (VX) around each earring; the bridge = points within G of BOTH the earring surface and the skin surface
(fills gaps up to 2G), kept only inside the earring's own FRONT (x,z) and SIDE (y,z) silhouettes eroded by ERODE, so the
earring's outline seen from the front, back, left and right does not change; at the stud (z above ZTOP below the top)
nothing is added.  Marching cubes + Taubin, union with manifold3d (face_id kept), new faces gold, keep the largest body.
usage: ear_join.py in.npz out.npz [--seed X Y Z ...] [--gap 0.6] [--vx 0.06]"""
import argparse, json, time
from pathlib import Path
import numpy as np
from scipy import ndimage, sparse
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components

ap = argparse.ArgumentParser()
ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--seed", type=float, nargs=3, action="append", default=None)
ap.add_argument("--label", type=int, default=3)
ap.add_argument("--skin", type=int, default=0)
ap.add_argument("--gap", type=float, default=0.6, help="G: bridge gaps up to 2G mm")
ap.add_argument("--vx", type=float, default=0.06)
ap.add_argument("--erode", type=float, default=0.15)
ap.add_argument("--sil", default="both", choices=["both", "front", "side"], help="silhouettes the join must stay inside")
ap.add_argument("--report")
a = ap.parse_args()
seeds = a.seed or [[8.1, 7.2, 166.0], [26.1, 4.8, 165.0]]
t0 = time.time()
z = np.load(a.inp); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]
C = V[F].mean(1)
g = np.flatnonzero(L == a.label)
n = len(g)
A = sparse.coo_matrix((np.ones(3 * n), (np.repeat(np.arange(n), 3), F[g].ravel())), shape=(n, len(V))).tocsr()
_, comp = connected_components(A @ A.T, directed=False)


def sample(fids, step):
    """surface points: vertices + centroids + edge midpoints of the faces (faces are ~0.05 mm here)"""
    P = V[F[fids]]
    return np.vstack([P.reshape(-1, 3), P.mean(1), (P + np.roll(P, 1, axis=1)).reshape(-1, 3) / 2])


def raster(P2, lo, shape):
    """2-D occupancy of points P2 (already in grid units) on a grid, closed to remove sampling holes"""
    m = np.zeros(shape, bool)
    ij = np.floor(P2).astype(int)
    ok = (ij >= 0).all(1) & (ij[:, 0] < shape[0]) & (ij[:, 1] < shape[1])
    m[ij[ok, 0], ij[ok, 1]] = True
    m = ndimage.binary_closing(m, iterations=2) | m
    return ndimage.binary_fill_holes(m)


fills = []
REP = {"earrings": []}
for s in seeds:
    k = g[np.argmin(np.linalg.norm(C[g] - np.asarray(s), axis=1))]
    ear = g[comp == comp[np.searchsorted(g, k)]]
    E = sample(ear, a.vx)
    lo, hi = E.min(0) - 1.6, E.max(0) + 1.6
    near = np.flatnonzero((L == a.skin) & (C >= lo).all(1) & (C <= hi).all(1))
    S = sample(near, a.vx)
    shp = np.ceil((hi - lo) / a.vx).astype(int) + 1
    gx, gy, gz = (lo[i] + np.arange(shp[i]) * a.vx for i in range(3))
    X, Y, Z = np.meshgrid(gx, gy, gz, indexing="ij")
    Q = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    dE, _ = cKDTree(E).query(Q, distance_upper_bound=a.gap + 0.01)
    dS, _ = cKDTree(S).query(Q, distance_upper_bound=a.gap + 0.01)
    br = ((dE <= a.gap) & (dS <= a.gap)).reshape(shp)
    er = int(round(a.erode / a.vx))
    front = raster((E[:, [0, 2]] - lo[[0, 2]]) / a.vx, lo, (shp[0], shp[2]))
    side = raster((E[:, [1, 2]] - lo[[1, 2]]) / a.vx, lo, (shp[1], shp[2]))
    front_e = ndimage.binary_erosion(front, iterations=er)
    side_e = ndimage.binary_erosion(side, iterations=er)
    keep = {"both": front_e[:, None, :] & side_e[None, :, :], "front": np.broadcast_to(front_e[:, None, :], shp),
            "side": np.broadcast_to(side_e[None, :, :], shp)}[a.sil]
    ztop = E[:, 2].max() - 2.0                      # the stud sits on the lobe already: nothing there
    fill = br & keep & (gz[None, None, :] <= ztop)
    # only pieces that touch both the earring and the skin band (a real bridge)
    lab, nl = ndimage.label(fill)
    vol = fill.sum() * a.vx ** 3
    REP["earrings"].append({"seed": s, "faces": int(len(ear)), "bbox": [E.min(0).round(2).tolist(), E.max(0).round(2).tolist()],
                            "bridge_raw_mm3": round(float(br.sum() * a.vx ** 3), 2), "fill_mm3": round(float(vol), 2), "pieces": int(nl)})
    print(f"earring at {np.round(s, 1)}: {len(ear)} faces, raw bridge {br.sum() * a.vx ** 3:.2f} mm3, inside both silhouettes "
          f"{vol:.2f} mm3 in {nl} piece(s)")
    fills.append((fill, lo))

from skimage import measure  # noqa: E402
import manifold3d as mf  # noqa: E402
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                            face_id=np.arange(len(F), dtype=np.uint32)))
if model.status() != mf.Error.NoError:
    raise SystemExit(f"part is not a valid manifold: {model.status()}")
fms = []
for fill, lo in fills:
    if fill.sum() < 8:
        continue
    fill = ndimage.binary_closing(fill, iterations=1) | fill
    fld = ndimage.gaussian_filter(np.pad(fill, 2).astype(np.float32), 0.7)
    vv, ff, _, _ = measure.marching_cubes(fld, 0.5, spacing=(a.vx,) * 3)
    Wv = vv - 2 * a.vx + lo
    nv = len(Wv)
    ii = np.r_[ff[:, 0], ff[:, 1], ff[:, 2], ff[:, 1], ff[:, 2], ff[:, 0]]
    jj = np.r_[ff[:, 1], ff[:, 2], ff[:, 0], ff[:, 0], ff[:, 1], ff[:, 2]]
    Am = sparse.csr_matrix((np.ones(len(ii)), (ii, jj)), shape=(nv, nv)); Am.data[:] = 1.0
    deg = np.asarray(Am.sum(1)).ravel()
    for _ in range(6):
        for lam in (0.5, -0.53):
            Wv = Wv + lam * (Am @ Wv / deg[:, None] - Wv)
    e1, e2 = Wv[ff[:, 1]] - Wv[ff[:, 0]], Wv[ff[:, 2]] - Wv[ff[:, 0]]
    if np.einsum("ij,ij->i", Wv[ff[:, 0]], np.cross(e1, e2)).sum() < 0:
        ff = ff[:, ::-1]
    fm = mf.Manifold(mf.Mesh(vert_properties=Wv.astype(np.float32), tri_verts=ff.astype(np.uint32)))
    if fm.status() != mf.Error.NoError:
        raise SystemExit(f"fill is not a valid manifold: {fm.status()}")
    fms.append(fm)
fm = mf.Manifold.batch_boolean(fms, mf.OpType.Add).as_original() if len(fms) > 1 else fms[0].as_original()
out = model + fm
parts = out.decompose()
if len(parts) > 1:
    vols = sorted([p.volume() for p in parts], reverse=True)
    print(f"  union has {len(parts)} bodies; keeping the largest, dropping {[round(v, 3) for v in vols[1:8]]} mm3")
    out = max(parts, key=lambda p: p.volume())
mg = out.to_mesh()
V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
run_idx, run_oid, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
tri_run = np.searchsorted(run_idx[1:], np.arange(len(F2)) * 3, side="right")
from_model = run_oid[tri_run] != fm.original_id()
L2 = np.full(len(F2), a.label, dtype=L.dtype); L2[from_model] = L[fid[from_model]]
o = {"v": V2, "f": F2.astype(z["f"].dtype), "l": L2}
for kk, v in z.items():
    if kk in ("v", "f", "l") or not hasattr(v, "__len__") or len(v) != len(F):
        continue
    arr = np.zeros(len(F2), dtype=v.dtype) if v.dtype == bool else np.full(len(F2), -1, dtype=v.dtype)
    arr[from_model] = v[fid[from_model]]; o[kk] = arr
np.savez(a.out, **o)
REP.update(faces=[int(len(F)), int(len(F2))], new_faces=int((~from_model).sum()), volume=[round(model.volume(), 1), round(out.volume(), 1)],
           bodies=len(out.decompose()), seconds=round(time.time() - t0, 1), gap=a.gap, vx=a.vx, erode=a.erode)
print(json.dumps(REP))
if a.report:
    json.dump(REP, open(a.report, "w"), indent=1)
print(f"wrote {a.out}")
