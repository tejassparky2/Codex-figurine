"""A3 step 0: union the A2d strength add-ons into the A2c figure (manifold3d, face_id carry, as a2d_build test union),
drop void bodies |vol| < 0.01, then decimate to ~1.0 M faces with scripts/f1/bambu_simplify.py (as a2b_decimate.py),
l / rgb / parent / kind per new face from the nearest original face with a matching normal.
out: work/figure_a3_union.npz (full density), work/figure_a3_geo.npz (~1 M). kind 20 = A2d add-on."""
import sys, time, json, numpy as np
from scipy.spatial import cKDTree
import manifold3d as mf
sys.path.insert(0, "../../../scripts"); from f1.bambu_simplify import simplify
t0 = time.time()
z = np.load("figure_a2c.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
L, RGB, PAR, K = z["l"], z["rgb"], z["parent"], z["kind"]
a = np.load("a2d_add.npz"); AV = a["v"].astype(np.float64); AF = a["f"].astype(np.int64); AL = a["l"]; AI = a["item"]
fig = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                          face_id=np.arange(len(F), dtype=np.uint32)))
print("figure", fig.status(), "vol %.1f" % fig.volume(), flush=True)
adds = []; base = len(F); LBL = [L]; ctr = cKDTree(V[F].mean(1))
RGBs = [RGB]; PARs = [PAR]; Ks = [K]
for it in np.unique(AI):
    fi = np.where(AI == it)[0]; ff = AF[fi]; vi, inv = np.unique(ff, return_inverse=True)
    vv = AV[vi]; ff2 = inv.reshape(-1, 3)
    m = mf.Manifold(mf.Mesh(vert_properties=vv.astype(np.float32), tri_verts=ff2.astype(np.uint32),
                            face_id=np.arange(base, base + len(ff2), dtype=np.uint32)))
    print(" item", it, len(ff2), m.status(), "vol %.2f" % m.volume(), flush=True)
    adds.append(m); LBL.append(AL[fi]); base += len(ff2)
    _, j = ctr.query(vv[ff2].mean(1)); RGBs.append(RGB[j]); PARs.append(np.full(len(ff2), -1, np.int32))
    Ks.append(np.full(len(ff2), 20, np.int8))
LBL = np.concatenate(LBL); RGBA = np.concatenate(RGBs); PARA = np.concatenate(PARs); KA = np.concatenate(Ks)
U = mf.Manifold.batch_boolean([fig] + adds, mf.OpType.Add)
parts = U.decompose(); vols = [p.volume() for p in parts]
print("union bodies", len(parts), "vols", sorted([round(x, 3) for x in vols])[-5:], flush=True)
keep = [p for p, vv in zip(parts, vols) if abs(vv) >= 0.01]
dropped = [round(vv, 4) for vv in vols if abs(vv) < 0.01]
U = keep[0] if len(keep) == 1 else mf.Manifold.batch_boolean(keep, mf.OpType.Add)
mesh = U.to_mesh(); uv = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64)
uf = np.asarray(mesh.tri_verts).astype(np.int64); fid = np.asarray(mesh.face_id).astype(np.int64)
e = np.sort(np.vstack([uf[:, [0, 1]], uf[:, [1, 2]], uf[:, [2, 0]]]), 1); _, c = np.unique(e, axis=0, return_counts=True)
info = dict(union_faces=int(len(uf)), bodies=len(U.decompose()), status=str(U.status()), volume=round(U.volume(), 1),
            figure_volume=round(fig.volume(), 1), dropped_bodies=dropped, edges_not2=int((c != 2).sum()),
            add_faces=int((fid >= len(F)).sum()))
print(info, "%.0f s" % (time.time() - t0), flush=True)
ul, urgb, upar, uk = LBL[fid], RGBA[fid], PARA[fid], KA[fid]
np.savez("figure_a3_union.npz", v=uv.astype(np.float32), f=uf.astype(np.int32), l=ul, rgb=urgb, parent=upar, kind=uk)
# ---- decimate
N = int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000
V2, F2, sinfo = simplify(uv, uf, count=N); V2 = np.asarray(V2, float); F2 = np.asarray(F2, np.int64)
cc = uv[uf].mean(1); c2 = V2[F2].mean(1)
def nrm(VV, FF):
    n = np.cross(VV[FF[:, 1]] - VV[FF[:, 0]], VV[FF[:, 2]] - VV[FF[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
n1, n2 = nrm(uv, uf), nrm(V2, F2)
dd, jj = cKDTree(cc).query(c2, k=8)
agree = np.einsum("ikj,ij->ik", n1[jj], n2) > 0.3
pick = np.where(agree.any(1), jj[np.arange(len(jj)), np.argmax(agree, 1)], jj[:, 0])
E = np.sort(np.r_[F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
m2 = mf.Manifold(mf.Mesh(vert_properties=V2.astype(np.float32), tri_verts=F2.astype(np.uint32)))
el = np.linalg.norm(V2[F2[:, 0]] - V2[F2[:, 1]], axis=1)
info.update(dec_faces=int(len(F2)), dec_edges_not2=int((cnt != 2).sum()), dec_bodies=len(m2.decompose()),
            dec_status=str(m2.status()), dec_volume=round(m2.volume(), 1), dec_edge_median=round(float(np.median(el)), 4),
            hausdorff_p99_c2=round(float(np.percentile(dd[:, 0], 99)), 4))
print(info, "%.0f s" % (time.time() - t0), flush=True)
np.savez("figure_a3_geo.npz", v=V2.astype(np.float32), f=F2.astype(np.int32), l=ul[pick], rgb=urgb[pick],
         parent=upar[pick], kind=uk[pick])
json.dump(info, open("a3_geo.json", "w"), indent=1)
print("done %.0f s" % (time.time() - t0))
