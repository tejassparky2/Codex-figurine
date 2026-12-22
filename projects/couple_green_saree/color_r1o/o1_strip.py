"""r1o step 1: strip the old Tripo jewellery clay (both earrings + the r1 nath) down to the skin.
Gold components near the three pieces are deleted, loose leftovers dropped, the holes closed (pymeshlab close_holes,
refined) and the new vertices faired (bi-Laplacian, old vertices fixed) -> smooth skin over the lobe / nostril.
-> work/bride_o_strip.npz (+ work/strip_info.json).  Working frame for the selection, part frame for the mesh."""
import json, numpy as np
import m_common as mc
from scipy import sparse
from scipy.sparse.csgraph import connected_components
import scipy.sparse.linalg as sla
import pymeshlab
GOLD, SKIN = 3, 0
CEN = {"earL": (24.35, -1.46, 170.57, 7.5), "earR": (8.92, 1.5, 170.73, 7.5), "nath": (16.05, -12.4, 173.52, 3.5)}
z, _ = mc.load_m("bride", "n"); V, F, L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64); v = z["v"]
C = V[F].mean(1)


def face_comps(sel):
    g = np.flatnonzero(sel)
    e = np.sort(np.concatenate([F[g][:, [0, 1]], F[g][:, [1, 2]], F[g][:, [2, 0]]]), 1); fi = np.tile(np.arange(len(g)), 3)
    key = e[:, 0] * (int(F.max()) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
    n, c = connected_components(sparse.coo_matrix((np.ones(same.sum()), (fi[o][:-1][same], fi[o][1:][same])), shape=(len(g),) * 2), directed=False)
    return g, c, n


rm = np.zeros(len(F), bool); info = {}
for k, (x, y, zz, r) in CEN.items():
    ball = np.linalg.norm(C - [x, y, zz], axis=1) < r
    g, c, n = face_comps(ball & (L == GOLD))
    ar = mc.r6.normals(V, F)[1]
    ca = np.bincount(c, ar[g], n); keep = np.flatnonzero(ca > 0.5)
    for ci in keep:
        rm[g[c == ci]] = True
    info[k] = {"gold_removed_mm2": round(float(ca[keep].sum()), 2), "pieces": int(len(keep))}
Fk = F[~rm]; Lk = L[~rm]
# drop loose leftovers (whole-mesh components other than the body)
g, c, n = face_comps(np.ones(len(Fk), bool)) if False else (None, None, None)
e = np.sort(np.concatenate([Fk[:, [0, 1]], Fk[:, [1, 2]], Fk[:, [2, 0]]]), 1); fi = np.tile(np.arange(len(Fk)), 3)
key = e[:, 0] * (int(Fk.max()) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
n, c = connected_components(sparse.coo_matrix((np.ones(same.sum()), (fi[o][:-1][same], fi[o][1:][same])), shape=(len(Fk),) * 2), directed=False)
big = np.argmax(np.bincount(c)); info["loose_faces_dropped"] = int((c != big).sum())
Fk = Fk[c == big]; Lk = Lk[c == big]
used = np.unique(Fk); remap = -np.ones(len(v), np.int64); remap[used] = np.arange(len(used))
vk = v[used]; Fk = remap[Fk]
ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(vertex_matrix=vk, face_matrix=Fk.astype(np.int32)))
ms.meshing_close_holes(maxholesize=4000, selected=False, newfaceselected=True, selfintersection=False, refinehole=True,
                       refineholeedgelen=pymeshlab.PureValue(0.12))
m = ms.current_mesh(); v2 = m.vertex_matrix().astype(np.float64); F2 = m.face_matrix().astype(np.int64)
assert np.abs(v2[:len(vk)] - vk).max() < 1e-9, "vertex order changed"
nf = len(F2) - len(Fk); assert (F2[:len(Fk)] == Fk).all(), "face order changed"
L2 = np.concatenate([Lk, np.full(nf, SKIN)])
newv = np.arange(len(vk), len(v2))
# fair: bi-Laplacian on new vertices, all old vertices fixed
E = np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]); E = np.unique(np.sort(E, 1), axis=0)
nv = len(v2); A = sparse.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(nv, nv)).tocsr()
deg = np.asarray(A.sum(1)).ravel(); Lap = sparse.diags(deg) - A
# local system: new vertices + 2 rings
loc = np.zeros(nv, bool); loc[newv] = True
for _ in range(3):
    loc |= np.asarray(A[loc].sum(0)).ravel() > 0
li = np.flatnonzero(loc); Ll = Lap[li][:, li]; Q = (Ll.T @ Ll).tocsr()
free = np.isin(li, newv); fx = ~free
x = v2[li].copy()
rhs = -Q[free][:, fx] @ x[fx]
x[free] = np.column_stack([sla.spsolve(Q[free][:, free].tocsc(), rhs[:, k]) for k in range(3)])
v2[li[free]] = x[free]
info.update({"faces_in": int(len(F)), "faces_removed": int(rm.sum()), "fill_faces": int(nf), "fill_verts": int(len(newv)),
             "faces_out": int(len(F2))})
# topology
e = np.sort(np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1)
_, cnt = np.unique(e[:, 0] * nv + e[:, 1], return_counts=True)
info["open_edges"] = int((cnt == 1).sum()); info["nonmanifold_edges"] = int((cnt > 2).sum())
np.savez(mc.WORK / "bride_o_strip.npz", v=v2, f=F2.astype(z["f"].dtype), l=L2.astype(z["l"].dtype),
         cap=np.concatenate([z["cap"][~rm][c == big], np.zeros(nf, z["cap"].dtype)]))
np.save(mc.WORK / "bride_o_strip_fill.npy", np.r_[np.zeros(len(Fk), bool), np.ones(nf, bool)])
json.dump(info, open(mc.WORK / "strip_info.json", "w"), indent=1); print(json.dumps(info))
