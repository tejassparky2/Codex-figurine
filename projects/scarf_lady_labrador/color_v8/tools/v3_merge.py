"""v3_merge.py: texture decides the colour, but only among the colours the approved r8m model had within R mm (prior from
v1_transfer). Then islands < 1.2 mm2 -> neighbours. work/m1.npz.   usage: v3_merge.py [R=2.5]"""
import numpy as np, sys
from scipy.spatial import cKDTree
from skimage.color import rgb2lab
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
J = "C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/"
R = float(sys.argv[1]) if len(sys.argv) > 1 else 2.5
t1 = np.load(J + "color_v8/work/t1.npz"); o = np.load(J + "color_r8/work/final_r8m.npz")
v = t1["v"].astype(np.float64); f = t1["f"].astype(np.int64); prior = t1["l"].astype(int)
c = v[f].mean(1)
ov = o["v"].astype(np.float64); oc = ov[o["f"]].mean(1); ol = o["l"].astype(int)
near = np.zeros((len(f), 8))
for k in range(8):
    T = cKDTree(oc[ol == k]); near[:, k], _ = T.query(c, workers=-1, distance_upper_bound=R + 1)
allowed = near < R
rgb = t1["rgb"].astype(float)[f].mean(1); Lab = rgb2lab(rgb[None] / 255)[0]
ART = {0: [(225, 180, 150), (200, 150, 120), (170, 120, 95)], 1: [(47, 42, 39), (61, 57, 56), (36, 33, 40), (20, 20, 20)], 2: [(245, 245, 240), (215, 215, 210)],
       3: [(33, 93, 118), (20, 50, 120), (30, 60, 140)], 4: [(253, 192, 47), (254, 202, 97)], 5: [(139, 145, 147)],
       6: [(244, 207, 161), (242, 213, 179), (253, 224, 194), (200, 170, 130)], 7: [(179, 102, 90), (220, 120, 130)]}
Dk = np.full((len(f), 8), 1e9)
for k, cs in ART.items():
    for col in cs:
        L = rgb2lab(np.array([[col]], float) / 255)[0, 0]; Dk[:, k] = np.minimum(Dk[:, k], np.linalg.norm(Lab - L, axis=1))
Dk[~allowed] = 1e9
l = Dk.argmin(1); none = ~allowed.any(1); l[none] = prior[none]
print("changed vs prior %.1f %%" % (100 * (l != prior).mean()))
# islands
nv = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); A = np.linalg.norm(nv, axis=1) / 2
fa = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); fa.sort(1); ix = np.tile(np.arange(len(f)), 3)
k_ = fa[:, 0] * len(v) + fa[:, 1]; od = np.argsort(k_, kind="stable"); s = k_[od]; e = np.where(s[1:] == s[:-1])[0]
a, b = ix[od][e], ix[od][e + 1]; ln = np.linalg.norm(v[fa[od][e][:, 0]] - v[fa[od][e][:, 1]], axis=1)
for it in range(10):
    m = l[a] == l[b]; n, cc = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(f),) * 2), directed=False)
    ar = np.bincount(cc, A); sm = ar[cc] < 1.2
    if not sm.any(): break
    q = l[a] != l[b]; B = np.zeros((n, 8)); np.add.at(B, (cc[a[q]], l[b[q]]), ln[q]); np.add.at(B, (cc[b[q]], l[a[q]]), ln[q])
    nb = B.argmax(1); l[sm] = nb[cc][sm]; print("islands pass", it, int(sm.sum()))
print(np.bincount(l, minlength=8))
np.savez(J + "color_v8/work/m1.npz", v=t1["v"], f=t1["f"], l=l.astype(np.int16), rgb=t1["rgb"])
