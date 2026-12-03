"""Grandma, 2026-12-03 (owner: "fix color leaks in hair and hands"): the left cuff's gold spilled onto the kurta
beside it (Tripo fused cuff and hip). Keep gold only on the cuff ring: inside a box around the left cuff, split the
gold along creases sharper than 45 deg, keep the largest piece (the ring, 164 mm2 like the clean right cuff at 165 mm2),
paint the rest red; then fold islands under 1 mm2 in that box into their neighbour colour. Face count unchanged, so
the support-blocker mask of the brow-gap glasses still lines up.
usage: python cuff_fix.py in.npz out.npz"""
import sys
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

GOLD, RED = 7, 6
z = np.load(sys.argv[1]); d = {k: z[k] for k in z.files}
v, f, l = d["v"].astype(float), d["f"].astype(np.int64), d["l"].astype(int).copy()
V = v[f]; nrm = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); area = 0.5 * np.linalg.norm(nrm, axis=1)
nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12; c = V.mean(1)
box = (c[:, 0] > -10.5) & (c[:, 2] > 43) & (c[:, 2] < 55)
e = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1).reshape(-1, 2), 1)
key = e[:, 0] * (len(v) + 1) + e[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]
same = np.flatnonzero(ks[1:] == ks[:-1]); fi = np.repeat(np.arange(len(f)), 3)[o]; a, b = fi[same], fi[same + 1]
def comps(mask, extra=None):
    ok = mask[a] & mask[b] & (l[a] == l[b])
    if extra is not None: ok &= extra
    return connected_components(sp.coo_matrix((np.ones(ok.sum()), (a[ok], b[ok])), shape=(len(f), len(f))), directed=False)[1]
smooth = (nrm[a] * nrm[b]).sum(1) > np.cos(np.radians(45))
g = box & (l == GOLD)
lab = comps(g, smooth); ar = np.bincount(lab[g], weights=area[g]); ring = np.argmax(ar)
spill = g & (lab != ring); l[spill] = RED
print(f"ring {ar[ring]:.1f} mm2 kept gold; {spill.sum()} faces ({area[spill].sum():.1f} mm2) gold -> red")
for it in range(3):  # fold small islands in the box into the neighbour colour
    lab = comps(box); ca = np.bincount(lab, weights=area, minlength=lab.max() + 1)
    isl = box & (ca[lab] < 1.0); x = a[(l[a] != l[b]) & isl[a]]; y = b[(l[a] != l[b]) & isl[a]]
    if not len(x): break
    new = l.copy(); new[x] = l[y]; ch = isl & (new != l)
    # whole island takes the colour of its first foreign neighbour
    for k in np.unique(lab[ch]): m = (lab == k) & box; l[m] = new[ch & (lab == k)][0]
    print(f"pass {it}: {ch.sum()} island faces folded")
d["l"] = l.astype(z["l"].dtype); np.savez_compressed(sys.argv[2], **d); print("wrote", sys.argv[2])
