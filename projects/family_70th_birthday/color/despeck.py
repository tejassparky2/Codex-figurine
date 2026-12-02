"""Family 70th round 12: last pass, merge colour pieces smaller than AMIN mm2 inside the face windows into the
colour that surrounds them (edge-length vote).  The eye DRAWING (views/eye_cls.npy >= 1, +0.3 mm) is never touched.
(Teeth grown to the lip crease left skin dots inside the white; the girl's closed mouth had white dots.)
usage: python despeck.py in.npz out.npz"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import meshops  # noqa: E402
from face_geo import WIN  # noqa: E402

AMIN = 0.3

src, dst = sys.argv[1], sys.argv[2]
z = np.load(src)
V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
L = np.asarray(z["l"]).astype(int); par = np.asarray(z["parent"])
person = np.load(H / "person.npy").astype(int)[par]
_, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
win = np.zeros(len(F), bool)
for p, (x0, x1, z0, z1) in WIN.items():
    win |= (person == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
E = np.load(H / "views" / "eye_cls.npy"); Ed = ndi.binary_dilation(E >= 1, iterations=12)
r = ((125.0 - c[:, 2]) * 40).astype(int); q = ((c[:, 0] + 90.0) * 40).astype(int)
ok = (r >= 0) & (r < E.shape[0]) & (q >= 0) & (q < E.shape[1])
eye = np.zeros(len(F), bool); eye[ok] = Ed[r[ok], q[ok]]
fa, fb, ev = meshops.face_adjacency(F, len(V))
elen = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
total = 0.0
for it in range(3):
    same = (L[fa] == L[fb]) & (person[fa] == person[fb])
    n, cc = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))),
                                 directed=False)
    ca = np.bincount(cc, weights=area, minlength=n)
    cw = np.bincount(cc, weights=win.astype(float), minlength=n) > 0
    ce = np.bincount(cc, weights=eye.astype(float), minlength=n) > 0
    small = cw & ~ce & (ca < AMIN)
    d = ~same & (person[fa] == person[fb]) & (small[cc[fa]] ^ small[cc[fb]])
    a_ = np.where(small[cc[fa[d]]], cc[fa[d]], cc[fb[d]]); b_ = np.where(small[cc[fa[d]]], fb[d], fa[d])
    vt = coo_matrix((elen[d], (a_, L[b_])), shape=(n, 10)).tocsr()
    has = np.asarray(vt.sum(1)).ravel() > 0
    newc = np.asarray(vt.argmax(1)).ravel()
    m = small[cc] & has[cc]
    if not m.any():
        break
    total += area[m].sum()
    L[m] = newc[cc[m]]
print(f"merged {total:.2f} mm2 of pieces < {AMIN} mm2 in the face windows")
np.savez(dst, v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par)
print("wrote", dst)
