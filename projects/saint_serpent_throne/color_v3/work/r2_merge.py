"""r2 owner change "No base for this there already base in art right": undo the z = 7.0 plane cut. Exact manifold3d
union of the saint and the 7 mm plinth slab (both cut from ONE original mesh, so the union IS the original plinth: the
two coplanar z = 7 caps cancel, no seam, flat bottom at z = 0). Labels and glue caps carried by face_id.
usage: r2_merge.py SAINT.npz BASE.npz BASE_CAPSRC.npz OUT.npz"""
import sys, json
import numpy as np, manifold3d as m3
sys.path[:0] = ["../../../../scripts"]
import meshops
sa, ba, bcap, out = sys.argv[1:5]
A = np.load(sa); B = np.load(ba)
la = A["l"].astype(np.int64); lb = B["l"].astype(np.int64)
ca = A["cap"].astype(bool); cb = np.load(bcap)["cap"].astype(bool)
def mk(v, f, fid):
    return m3.Manifold(m3.Mesh(vert_properties=np.array(v, np.float32, order="C", copy=True),
                               tri_verts=np.array(f, np.uint32, order="C", copy=True), face_id=np.ascontiguousarray(fid, np.uint32)))
na = len(A["f"])
U = mk(A["v"], A["f"], np.arange(na)) + mk(B["v"], B["f"], na + np.arange(len(B["f"])))
o = U.to_mesh(); V = np.asarray(o.vert_properties)[:, :3].astype(float); F = np.asarray(o.tri_verts).astype(np.int64)
fid = np.asarray(o.face_id).astype(np.int64)
L = np.where(fid < na, la[np.minimum(fid, na - 1)], lb[np.clip(fid - na, 0, len(lb) - 1)])
cap = np.where(fid < na, ca[np.minimum(fid, na - 1)], cb[np.clip(fid - na, 0, len(cb) - 1)])
c = V[F].mean(1)
# what is left of the z = 7 caps after the union (must be none on the outside)
seam_left = cap & (np.abs(c[:, 2] - 7.0) < 0.05)
fa, fb, ev = meshops.face_adjacency(F, len(V))
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
nb = connected_components(coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(F), len(F))), directed=False)[0]
E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
rep = {"status": str(U.status()), "faces": int(len(F)), "bodies": int(nb), "open_edges": int((cnt == 1).sum()), "nonmanifold_edges": int((cnt > 2).sum()),
       "volume_mm3": round(U.volume(), 1), "vol_saint_plus_base_mm3": round(mk(A["v"], A["f"], np.arange(na)).volume() + mk(B["v"], B["f"], np.arange(len(B["f"]))).volume(), 1),
       "z_min": round(float(V[:, 2].min()), 3), "z_max": round(float(V[:, 2].max()), 3),
       "bottom_flat_faces_mm2": round(float(meshops.face_areas(V, F)[np.abs(c[:, 2]) < 0.01].sum()), 1),
       "z7_cap_faces_left": int(seam_left.sum()), "cap_faces": int(cap.sum())}
print(json.dumps(rep, indent=1)); json.dump(rep, open(out.replace(".npz", ".json"), "w"), indent=1)
np.savez(out, v=V, f=F.astype(np.int32), l=L.astype(np.int8), cap=cap)
