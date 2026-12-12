"""Owner 2026-12-12 ("neck was broken while removing support it was so fragile"): union a smooth skin-coloured
neck column with the figure.  Elliptic rings, centre (cx, cy), semi-axes (ax, ay) between z0 and z1, eased ends so
it dies inside the collar and the head.  Labels kept per source face (manifold face_id), new faces = skin (0).
Usage: a22_neck_column.py src.npz dst.npz ax ay"""
import sys, numpy as np, manifold3d as mf
src, dst = sys.argv[1], sys.argv[2]; ax, ay = float(sys.argv[3]), float(sys.argv[4])
cx, cy, z0, z1 = 1.9, -0.1, 82.0, 91.5
z = dict(np.load(src)); V = z["v"].astype(np.float64); F = z["f"]; L = z["l"]
def s(t):   # radius scale: 0.75 at the bottom (inside the collar), 1 from 83.5 to 87.5, dome to 0.35 at the top
    lo = 0.75 + 0.25 * np.clip((t - z0) / 1.5, 0, 1) ** 0.5
    hi = np.where(t > 87.5, np.sqrt(np.clip(1 - ((t - 87.5) / (z1 - 87.5 + 0.3)) ** 2, 0.12, 1)), 1.0)
    return lo * hi
nz, na = 60, 160
zs = np.linspace(z0, z1, nz); th = np.linspace(0, 2 * np.pi, na, endpoint=False)
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
me = trimesh.Trimesh(V, F, process=False); fn = me.face_normals
O = np.array([[cx, cy, t] for t in zs for a in th]); D = np.array([[np.cos(a), np.sin(a), 0.0] for t in zs for a in th])
loc, ir, it = RayMeshIntersector(me).intersects_location(O, D, multiple_hits=False)
rh = np.full(len(O), 0.0); lab = np.full(len(O), -1); nzh = np.zeros(len(O))
rh[ir] = np.linalg.norm(loc[:, :2] - O[ir, :2], axis=1); lab[ir] = L[it]; nzh[ir] = fn[it, 2]
tgt = np.array([np.hypot(ax * s(t) * np.cos(a), ay * s(t) * np.sin(a)) for t in zs for a in th])
Zc = O[:, 2]
grow_ok = (Zc >= 86.0) | ((lab == 0) & (np.abs(nzh) < 0.6))   # collar zone (z < 86) capped inside the collar; above it the dome dies in the head
r = np.where(grow_ok, tgt, np.minimum(tgt, rh - 0.15))
r = np.maximum(r, 0.3)
# smooth r around each ring and along z so the cap edges do not step
R2 = r.reshape(nz, na)
for _ in range(6):
    R2 = 0.5 * R2 + 0.25 * (np.roll(R2, 1, 1) + np.roll(R2, -1, 1))
    R2[1:-1] = 0.5 * R2[1:-1] + 0.25 * (R2[:-2] + R2[2:])
capped = ~grow_ok.reshape(nz, na); R2 = np.where(capped, np.minimum(R2, (rh - 0.15).reshape(nz, na)), R2)
r = np.maximum(R2.ravel(), 0.3)
print(f"rings: {grow_ok.sum()} of {len(O)} ring points on bare neck; capped elsewhere")
P = O + D * r[:, None]
P = np.vstack([P, [[cx, cy, z0], [cx, cy, z1]]]); b, tp = len(P) - 2, len(P) - 1
T = []
for i in range(nz - 1):
    for j in range(na):
        a0, a1 = i * na + j, i * na + (j + 1) % na; c0, c1 = a0 + na, a1 + na
        T += [[a0, a1, c1], [a0, c1, c0]]
for j in range(na):
    T += [[b, (j + 1) % na, j], [tp, (nz - 1) * na + j, (nz - 1) * na + (j + 1) % na]]
col = mf.Manifold(mf.Mesh(vert_properties=P.astype(np.float32), tri_verts=np.array(T, np.uint32)))
if col.status() != mf.Error.NoError or col.volume() <= 0:
    raise SystemExit(f"column invalid {col.status()} vol {col.volume()}")
col = col.as_original()
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32), face_id=np.arange(len(F), dtype=np.uint32)))
if model.status() != mf.Error.NoError: raise SystemExit(f"figure not manifold: {model.status()}")
out = model + col; mg = out.to_mesh()
V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
run_idx = np.asarray(mg.run_index); run_oid = np.asarray(mg.run_original_id); fid = np.asarray(mg.face_id)
tri_run = np.searchsorted(run_idx[1:], np.arange(len(F2)) * 3, side="right")
from_model = run_oid[tri_run] != col.original_id()
L2 = np.zeros(len(F2), L.dtype); L2[from_model] = L[fid[from_model]]
print(f"union {len(F):,} -> {len(F2):,} faces, new skin faces {int((~from_model).sum()):,}, volume {model.volume():.0f} -> {out.volume():.0f} mm3, genus {out.genus()}")
z["v"] = V2.astype(z["v"].dtype); z["f"] = F2.astype(z["f"].dtype); z["l"] = L2
for k in list(z):
    if k not in ("v", "f", "l") and hasattr(z[k], "__len__") and len(z[k]) == len(F): z.pop(k); print("dropped per-face key", k)
np.savez(dst, **z)
