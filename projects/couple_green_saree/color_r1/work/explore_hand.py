import sys; sys.path.insert(0, "scripts")
import numpy as np, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = np.load("projects/couple_green_saree/scan_r1/rough.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); lab = z["l"].astype(int)
P = np.load("projects/couple_green_saree/seg_r1/person.npy")
c = V[F].mean(1)
nrm, area = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V))
seam = P[fa] != P[fb]
sc = c[fa[seam]]
print("seam faces", seam.sum())
# cluster seam points
import scipy.cluster.vq as vq
for zlo in range(60, 200, 10):
    k = (sc[:, 2] >= zlo) & (sc[:, 2] < zlo + 10)
    if k.any():
        print(zlo, k.sum(), "x %.1f..%.1f y %.1f..%.1f" % (sc[k, 0].min(), sc[k, 0].max(), sc[k, 1].min(), sc[k, 1].max()))
# her skin faces near his cuff: her (P==1) & skin & front y<-5 & x<10 & z 115..150
m = (P == 1) & (lab == 4) & (c[:, 1] < 0) & (c[:, 0] < 12) & (c[:, 2] > 110) & (c[:, 2] < 150)
print("her skin front-left candidate area", area[m].sum())
s = m[fa] & m[fb]
n, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F), len(F))), directed=False)
ca = np.bincount(cp[m], area[m], n)
for ci in np.argsort(-ca)[:6]:
    if ca[ci] < 1: break
    k = (cp == ci) & m
    print("comp", ci, "%.1f mm2" % ca[ci], "x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (c[k,0].min(), c[k,0].max(), c[k,1].min(), c[k,1].max(), c[k,2].min(), c[k,2].max()))
