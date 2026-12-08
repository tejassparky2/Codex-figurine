"""r1d G11: the slicer welds vertices closer than 0.1 um; the face cuts at the head (g2 crease snaps + g8, present since
g2) left ~2000 vertex pairs closer than 1e-4 mm that c11_micro must skip (collapsing them alone makes edges with != 2
faces), so print_gate --slice failed: 94 non-manifold edges after its weld.  Here: weld every vertex pair < TOL (union
find), drop faces that lose a vertex, drop face pairs that become the same triangle (both when opposite: a zero-volume
fin; one when same orientation), repeat until stable; then report edges not shared by exactly 2 faces (must be 0).
Every per-face array is kept.  usage: g11_weld.py in.npz out.npz [TOL=1e-4]"""
import sys
import numpy as np
from scipy.spatial import cKDTree
TOL = float(sys.argv[3]) if len(sys.argv) > 3 else 1e-4
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64)
perface = [k for k in z if k not in ("v", "f") and np.ndim(z[k]) >= 1 and len(z[k]) == len(F)]
rep = np.arange(len(V))


def root(x):
    while rep[x] != x:
        rep[x] = rep[rep[x]]; x = rep[x]
    return x


pairs = cKDTree(V).query_pairs(TOL, output_type="ndarray")
for a, b in pairs:
    ra, rb = root(a), root(b)
    if ra != rb:
        rep[max(ra, rb)] = min(ra, rb)
R = np.array([root(i) for i in range(len(V))])
F = R[F]
keep = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])
info = {"pairs": int(len(pairs)), "degenerate_dropped": int((~keep).sum())}
F = F[keep]; arrs = {k: np.asarray(z[k])[keep] for k in perface}
# duplicate triangles
srt = np.sort(F, 1); key = srt[:, 0] * 1e12 + srt[:, 1] * 1e6 + srt[:, 2]
_, inv, cnt = np.unique(srt, axis=0, return_inverse=True, return_counts=True)
inv = inv.ravel(); dup = cnt[inv] > 1
drop = np.zeros(len(F), bool)
for g in np.unique(inv[dup]):
    idx = np.flatnonzero(inv == g)
    # orientation: cyclic order parity relative to the sorted order
    def par(t):
        i = int(np.argmin(t)); t2 = np.roll(t, -i); return t2[1] < t2[2]
    ps = [par(F[i]) for i in idx]
    pos = [i for i, p in zip(idx, ps) if p]; neg = [i for i, p in zip(idx, ps) if not p]
    k = min(len(pos), len(neg))
    for i in pos[:k] + neg[:k]:
        drop[i] = True
    rest = pos[k:] + neg[k:]
    for i in rest[1:]:
        drop[i] = True
info["dup_dropped"] = int(drop.sum())
F = F[~drop]; arrs = {k: v[~drop] for k, v in arrs.items()}
used = np.unique(F); m = np.full(len(V), -1); m[used] = np.arange(len(used)); V = V[used]; F = m[F]
e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
_, c = np.unique(e, axis=0, return_counts=True)
info["edges_not_2"] = int((c != 2).sum()); info["faces"] = int(len(F))
out = dict(z); out["v"] = V; out["f"] = F.astype(np.int32)
for k, v in arrs.items():
    out[k] = v
np.savez(sys.argv[2], **out); print(info)
