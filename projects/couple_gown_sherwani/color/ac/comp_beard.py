import sys; from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\scripts")
import meshops
z = np.load("whole/final_r2v.npz")
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), np.asarray(z["l"]).astype(int)
P = np.load("person_r2.npy").astype(int)[np.asarray(z["parent"])]
nrm, area = meshops.face_normals_areas(V, F); c = V[F].mean(1)
fa, fb, _ = meshops.face_adjacency(F, len(V))
zone = (P == 1) & (c[:, 2] > 94) & (c[:, 2] < 118) & (c[:, 0] > 14) & (c[:, 0] < 56)
print("zone labels mm2", {k: round(float(area[zone & (L == k)].sum()), 1) for k in range(5)})
for lab in (1, 0):
    sel = zone & (L == lab)
    k = sel[fa] & sel[fb]
    nc, comp = connected_components(coo_matrix((np.ones(k.sum()), (fa[k], fb[k])), shape=(len(F),)*2), directed=False)
    ca = np.bincount(comp[sel], weights=area[sel], minlength=nc)
    for j in np.argsort(-ca)[:12]:
        if ca[j] < 0.3: break
        m = sel & (comp == j); lo, hi = c[m].min(0), c[m].max(0)
        print(lab, f"{ca[j]:7.1f} mm2 x {lo[0]:5.1f}..{hi[0]:5.1f} y {lo[1]:5.1f}..{hi[1]:5.1f} z {lo[2]:5.1f}..{hi[2]:5.1f} n {np.round((nrm[m]*area[m,None]).sum(0)/area[m].sum(),2)}")
