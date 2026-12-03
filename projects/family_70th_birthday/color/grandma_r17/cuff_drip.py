"""Fourth step on grandma's left cuff: the gold drip where the cuff meets the hip sits across a softer crease (30 deg).
Split the cuff gold at 30 deg; every piece except the ring (largest) that is smaller than MAX mm2 goes red.
usage: python cuff_drip.py in.npz out.npz [MAX]"""
import sys
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
z = np.load(sys.argv[1]); d = {k: z[k] for k in z.files}; MX = float(sys.argv[3]) if len(sys.argv) > 3 else 15
v, f, l = d["v"].astype(float), d["f"].astype(np.int64), d["l"].copy()
V = v[f]; n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); area = 0.5 * np.linalg.norm(n, axis=1)
n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; c = V.mean(1)
g = (c[:, 0] > -10.5) & (c[:, 2] > 43) & (c[:, 2] < 55) & (l == 7)
e = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1).reshape(-1, 2), 1)
key = e[:, 0] * (len(v) + 1) + e[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]
same = np.flatnonzero(ks[1:] == ks[:-1]); fi = np.repeat(np.arange(len(f)), 3)[o]; x, y = fi[same], fi[same + 1]
ok = g[x] & g[y] & ((n[x] * n[y]).sum(1) > np.cos(np.radians(30)))
lab = connected_components(sp.coo_matrix((np.ones(ok.sum()), (x[ok], y[ok])), shape=(len(f), len(f))), directed=False)[1]
gi = np.flatnonzero(g); ar = np.bincount(lab[gi], weights=area[gi]); ring = np.argmax(ar)
for k in np.argsort(-ar)[:6]:
    m = gi[lab[gi] == k]; print(f"piece {ar[k]:7.2f} mm2 centre {c[m].mean(0).round(1)} normal {n[m].mean(0).round(2)}")
drop = gi[(lab[gi] != ring) & (ar[lab[gi]] < MX)]; l[drop] = 6
print(f"{len(drop)} faces ({area[drop].sum():.2f} mm2) gold -> red"); d["l"] = l; np.savez_compressed(sys.argv[2], **d)
