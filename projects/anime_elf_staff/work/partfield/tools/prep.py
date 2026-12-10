"""Decimate figure_a5.npz (read-only) to ~150 k faces, write Y-up OBJ for PartField + map of decimated->labels."""
import sys, time, numpy as np, pymeshlab
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
W = r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work"
TGT = int(sys.argv[1]) if len(sys.argv) > 1 else 150000
t = time.time()
d = np.load(W + "/figure_a5.npz"); V = d["v"].astype(np.float64); F = d["f"].astype(np.int32); L = d["l"]
ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(V, F))
ms.meshing_decimation_quadric_edge_collapse(targetfacenum=TGT, preservetopology=True, preservenormal=True,
                                            qualitythr=0.5, planarquadric=True)
m = ms.current_mesh(); v = m.vertex_matrix(); f = m.face_matrix()
print("decimated", len(f), "faces", round(time.time() - t, 1), "s")
# components
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
ncomp, _ = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v),) * 2), directed=False)
print("vertex components", ncomp)
# labels for decimated faces: nearest full-res face centroid
cf = V[F].mean(1); cd = v[f].mean(1)
_, idx = cKDTree(cf).query(cd); ld = L[idx]
np.savez(W + "/partfield/data_dec.npz", v=v, f=f, l=ld)
vy = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)   # Z-up mm -> Y-up (Objaverse glb convention)
with open(W + "/partfield/data/elf_a5.obj", "w") as fh:
    fh.write("".join("v %.5f %.5f %.5f\n" % tuple(p) for p in vy))
    fh.write("".join("f %d %d %d\n" % tuple(q + 1) for q in f))
print("labels", np.bincount(ld), "total", round(time.time() - t, 1), "s")
