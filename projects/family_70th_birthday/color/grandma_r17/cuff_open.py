"""Second pass on grandma's left cuff (after cuff_fix.py): morphological opening of the gold in the cuff box, so
only the ring band stays gold. Erode: gold faces closer than R mm to a non-gold face are dropped; keep the largest
eroded piece (the band core); dilate: gold faces within R mm of that core come back. Gold not reached -> red.
Removes the 1 mm gold dot in the fold and the drip under the band. usage: python cuff_open.py in.npz out.npz [R]"""
import sys
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
GOLD, RED = 7, 6
R = float(sys.argv[3]) if len(sys.argv) > 3 else 0.9
z = np.load(sys.argv[1]); d = {k: z[k] for k in z.files}
v, f, l = d["v"].astype(float), d["f"].astype(np.int64), d["l"].astype(int).copy()
V = v[f]; area = 0.5 * np.linalg.norm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), axis=1); c = V.mean(1)
box = (c[:, 0] > -10.5) & (c[:, 2] > 43) & (c[:, 2] < 55)
g = np.flatnonzero(box & (l == GOLD)); ng = np.flatnonzero(((c[:, 0] > -12.5) & (c[:, 2] > 41) & (c[:, 2] < 57)) & (l != GOLD))
dist = cKDTree(c[ng]).query(c[g])[0]; core = g[dist > R]
e = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1).reshape(-1, 2), 1)
key = e[:, 0] * (len(v) + 1) + e[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]
same = np.flatnonzero(ks[1:] == ks[:-1]); fi = np.repeat(np.arange(len(f)), 3)[o]; a, b = fi[same], fi[same + 1]
m = np.zeros(len(f), bool); m[core] = True; ok = m[a] & m[b]
lab = connected_components(sp.coo_matrix((np.ones(ok.sum()), (a[ok], b[ok])), shape=(len(f), len(f))), directed=False)[1]
ar = np.bincount(lab[core], weights=area[core]); keep = core[lab[core] == np.argmax(ar)]
back = cKDTree(c[keep]).query(c[g])[0] <= R + 1e-9
drop = g[~back]; l[drop] = RED
print(f"core {area[keep].sum():.1f} mm2 of {area[g].sum():.1f}; {len(drop)} faces ({area[drop].sum():.2f} mm2) gold -> red; "
      f"gold left in box {area[g[back]].sum():.1f} mm2")
d["l"] = l.astype(z["l"].dtype); np.savez_compressed(sys.argv[2], **d); print("wrote", sys.argv[2])
