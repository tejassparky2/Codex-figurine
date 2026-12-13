"""krishna color_r1 s7 (copy of seated_sweatshirt_mala/color_r1/s7_final.py, 6 labels, out work/krishna_r1.npz): final_r1.npz = clean.npz, coplanar same-paint stars removed (scripts/compact_paint.compact, PROVEN P3:
compact after the cuts), with the per-face protect mask carried as an integer field (compact only merges faces whose
every field agrees).  Then mesh checks: open / non-manifold edges, bodies, label areas, faces.
in : work/clean.npz, work/edges_protect.npy        out: final_r1.npz (v, f, l, parent, protect), final_r1.json
usage: s7_final.py"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, job
import compact_paint, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

z = dict(np.load(job.W / "clean.npz"))
arr = {"v": np.asarray(z["v"], np.float64), "f": np.asarray(z["f"], np.int64), "l": np.asarray(z["l"]).astype(np.int64),
       "parent": np.asarray(z["parent"]).astype(np.int64),
       "protect": np.load(job.W / "edges_protect.npy").astype(np.int64)}
n0 = len(arr["f"])
out = compact_paint.compact(arr)
V, F, L = out["v"], out["f"], out["l"]
used = np.unique(F); remap = np.full(len(V), -1, np.int64); remap[used] = np.arange(len(used))
V = V[used]; F = remap[F]
_, _, cnt = meshops.unique_edges(F, len(V))
fa, fb, _ = meshops.face_adjacency(F, len(V))
nb, _ = connected_components(coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(F), len(F))), directed=False)
A = meshops.face_areas(V, F)
rep = {"faces_in": n0, "faces": int(len(F)), "verts": int(len(V)), "open_edges": int((cnt == 1).sum()),
       "nonmanifold_edges": int((cnt > 2).sum()), "bodies": int(nb),
       "label_mm2": {job.NAMES[i]: round(float(A[L == i].sum()), 1) for i in range(6)},
       "label_pct": {job.NAMES[i]: round(float(A[L == i].sum() / A.sum() * 100), 2) for i in range(6)},
       "size_mm": np.round(V.max(0) - V.min(0), 2).tolist(), "protect_faces": int(out["protect"].sum())}
np.savez(job.W / "krishna_r1.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8),
         parent=out["parent"].astype(np.int32), protect=out["protect"].astype(bool))
np.save(job.W / "krishna_r1_protect.npy", out["protect"].astype(bool))
json.dump(rep, open(job.W / "krishna_r1.json", "w"), indent=1)
print(json.dumps(rep, indent=1))
