"""A2d prune: drop add pieces that do not overlap the figure (floating crumbs), redo the test union."""
import json, numpy as np, manifold3d as mf
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = np.load("figure_a2b.npz"); V = z["v"]; F = z["f"]; L = z["l"]
fig = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32), face_id=np.arange(len(F), dtype=np.uint32)))
a = np.load("a2d_add.npz"); av, af, al, ai = a["v"], a["f"], a["l"], a["item"]
nv = len(av); g = coo_matrix((np.ones(len(af) * 3), (np.repeat(np.arange(len(af)), 3), af.ravel())), shape=(len(af), nv)).tocsr()
_, cv = connected_components(coo_matrix((np.ones(len(af) * 2), (np.r_[af[:, 0], af[:, 1]], np.r_[af[:, 1], af[:, 2]])), shape=(nv, nv)), directed=False)
cf = cv[af[:, 0]]
keepf = np.zeros(len(af), bool); dropped = []
for c in np.unique(cf):
    m = cf == c; ff = af[m]; u, inv = np.unique(ff.ravel(), return_inverse=True)
    part = mf.Manifold(mf.Mesh(vert_properties=av[u].astype(np.float32), tri_verts=inv.reshape(-1, 3).astype(np.uint32)))
    ov = (part ^ fig).volume() if part.volume() > 0 else 0.0
    if ov > 0.02: keepf |= m
    else: dropped.append(dict(item=int(ai[m][0]), volume=round(part.volume(), 3), overlap=round(ov, 4), faces=int(m.sum())))
print("dropped", dropped)
used = np.unique(af[keepf].ravel()); remap = -np.ones(nv, np.int64); remap[used] = np.arange(len(used))
nf = remap[af[keepf]]
np.savez_compressed("a2d_add.npz", v=av[used], f=nf.astype(np.int32), l=al[keepf], item=ai[keepf])
adds = mf.Manifold(mf.Mesh(vert_properties=av[used].astype(np.float32), tri_verts=nf.astype(np.uint32),
                           face_id=np.arange(len(F), len(F) + len(nf), dtype=np.uint32)))
U = fig + adds; mesh = U.to_mesh()
uv = np.asarray(mesh.vert_properties)[:, :3]; uf = np.asarray(mesh.tri_verts).astype(np.int32); fid = np.asarray(mesh.face_id).astype(np.int64)
LBL = np.r_[L, al[keepf]]
np.savez_compressed("a2d_union_test.npz", v=uv.astype(np.float32), f=uf, l=LBL[fid].astype(np.int16), kind=np.where(fid < len(F), 0, 20).astype(np.int8))
e = np.sort(np.vstack([uf[:, [0, 1]], uf[:, [1, 2]], uf[:, [2, 0]]]), 1); _, c = np.unique(e, axis=0, return_counts=True)
J = json.load(open("a2d_add.json"))
J["pruned"] = dropped
J["union_test"] = dict(faces=int(len(uf)), bodies=len(U.decompose()), status=str(U.status()), volume=round(U.volume(), 1), figure_volume=round(fig.volume(), 1), bad_edges=int((c != 2).sum()))
for it in J["items"]:
    it["volume_kept"] = round(float(mf.Manifold(mf.Mesh(vert_properties=av[used].astype(np.float32), tri_verts=nf[ai[keepf] == it["item"]].astype(np.uint32))).volume()), 2) if (ai[keepf] == it["item"]).any() else 0
json.dump(J, open("a2d_add.json", "w"), indent=1); print(J["union_test"])
