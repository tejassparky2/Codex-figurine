"""Bust 130: join the free forehead hair lock (fragile #15) to the forehead skin (owner 2026-12-10 "ok do it quick").
Capsules from each free centre-line point of the lock to the nearest skin point (+0.35 mm sink), radius R, meshed
(marching cubes), unioned (manifold3d, face_id kept), new faces = black (label 1).
usage: python fuse_lock.py in.npz fragile.json out.npz"""
import json, sys, time
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import measure
import manifold3d as mf
t0 = time.time()
src, fj, dst = sys.argv[1:4]
R, VX, SINK, FL = float(sys.argv[4]) if len(sys.argv) > 4 else 0.6, 0.05, 0.35, 1
z = dict(np.load(src)); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
feat = [f for f in json.load(open(fj))["features"] if f["id"] == 15][0]
P = np.array(feat["free_xyz"], float)
lo, hi = np.array(feat["bbox_min"]) - 3, np.array(feat["bbox_max"]) + 3
c = V[F].mean(1)
box = np.all((c > lo) & (c < hi), 1)
skin = np.where(box & (L == 0))[0]
tree = cKDTree(c[skin])
# skin point nearest each free point, but only skin BEHIND the lock (+y = into the head)
segs = []
for p in P:
    d, i = tree.query(p, k=40)
    q = c[skin[i]]
    ok = (q[:, 1] - p[1]) > 0.2
    if not ok.any():
        q = c[skin[i[:1]]]
    else:
        q = q[ok][:1]
    q = q[0]; u = (q - p) / (np.linalg.norm(q - p) + 1e-9)
    segs.append((p, q + SINK * u))
    print(f"  free {np.round(p,2)} -> skin {np.round(q,2)} gap {np.linalg.norm(q-p):.2f} mm")
gx = np.arange(lo[0], hi[0], VX); gy = np.arange(lo[1], hi[1], VX); gz = np.arange(lo[2], hi[2], VX)
G = np.stack(np.meshgrid(gx, gy, gz, indexing="ij"), -1)
dist = np.full(G.shape[:3], np.inf, np.float32)
for a, b in segs + [(segs[k][0], segs[k + 1][0]) for k in range(len(segs) - 1)] \
        + [(segs[k][1], segs[k + 1][1]) for k in range(len(segs) - 1)]:
    ab = b - a; t = np.clip(((G - a) @ ab) / (ab @ ab + 1e-12), 0, 1)
    dist = np.minimum(dist, np.linalg.norm(G - a - t[..., None] * ab, axis=-1).astype(np.float32))
# fill the sheet between the segments too: voxels inside the hull of consecutive quads, approximated by closing
fill = dist < R
fill = ndimage.binary_closing(fill, iterations=4) | fill
# hide the join behind the lock: keep only voxels whose front-view column (looking +y) first hits black hair,
# shrunk 2 voxels, and only behind that hit, so the front look is unchanged
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
import raycam
sc = raycam.scene_of(V, F)
XX, ZZ = np.meshgrid(gx, gz, indexing="ij")
org = np.stack([XX, np.full_like(XX, lo[1] - 20), ZZ], -1).reshape(-1, 3).astype(np.float32)
res = sc.run(org, np.repeat(np.array([[0, 1, 0]], np.float32), len(org), 0), output=1)
hit = res["geomID"] >= 0
lab = np.where(hit, L[np.clip(res["primID"], 0, len(F) - 1)], -1).reshape(XX.shape)
yh = np.where(hit, org[:, 1] + res["tfar"], np.inf).reshape(XX.shape)
sil = ndimage.binary_erosion(lab == 1, iterations=2)
behind = gy[None, :, None] > (yh[:, None, :] + 0.15)
fill &= sil[:, None, :] & behind
fld = ndimage.gaussian_filter(np.pad(fill, 2).astype(np.float32), 0.7)
vv, ff, _, _ = measure.marching_cubes(fld, 0.5, spacing=(VX, VX, VX))
vv = vv - 2 * VX + np.array([gx[0], gy[0], gz[0]])
e1 = vv[ff[:, 1]] - vv[ff[:, 0]]; e2 = vv[ff[:, 2]] - vv[ff[:, 0]]
if np.einsum("ij,ij->i", vv[ff[:, 0]], np.cross(e1, e2)).sum() < 0:
    ff = ff[:, ::-1]
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                            face_id=np.arange(len(F), dtype=np.uint32)))
assert model.status() == mf.Error.NoError, model.status()
fm = mf.Manifold(mf.Mesh(vert_properties=vv.astype(np.float32), tri_verts=ff.astype(np.uint32))).as_original()
assert fm.status() == mf.Error.NoError, fm.status()
out = model + fm
parts = out.decompose()
if len(parts) > 1:
    out = max(parts, key=lambda p: p.volume())
mg = out.to_mesh()
V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
run_idx, run_oid, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
tri_run = np.searchsorted(run_idx[1:], np.arange(len(F2)) * 3, side="right")
from_model = run_oid[tri_run] != fm.original_id()
L2 = np.full(len(F2), FL, dtype=z["l"].dtype); L2[from_model] = L[fid[from_model]]
nf = len(F); o = {"v": V2, "f": F2.astype(z["f"].dtype), "l": L2}
for k, v in z.items():
    if k in ("v", "f", "l") or not hasattr(v, "__len__") or len(v) != nf:
        continue
    a = np.zeros(len(F2), dtype=v.dtype) if (v.dtype == bool or v.dtype.kind == "u") else np.full(len(F2), -1, dtype=v.dtype)
    a[from_model] = v[fid[from_model]]; o[k] = a
np.savez(dst, **o)
np.savez(dst.replace(".npz", "_fill.npz"), v=vv, f=ff)
print(f"fill {fill.sum()*VX**3:.1f} mm3, new faces {int((~from_model).sum()):,} black; volume {model.volume():.0f} -> "
      f"{out.volume():.0f}; bodies {len(parts)}; {time.time()-t0:.0f} s -> {dst}")
