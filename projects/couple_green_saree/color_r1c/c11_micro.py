"""r1c: color_r1/s7_microedge.py (collapse micro edges < MIN mm, the PROVEN C10 MICRO 0.0003 step) made SAFE: when a
collapse would leave edges not shared by exactly 2 faces (groom r1c: 3-4 such edges at 3e-4 after the crop cuts), the
short edges touching those spots are skipped and the collapse is redone, until every edge is used twice.  Keeps every
per-face array.  usage: c11_micro.py in.npz out.npz [MIN=3e-4]"""
import sys
import numpy as np

MIN = float(sys.argv[3]) if len(sys.argv) > 3 else 3e-4
z = dict(np.load(sys.argv[1]))
V = np.asarray(z["v"], float); F = np.asarray(z["f"], np.int64); n = len(F)
e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
ln = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
short = np.unique(np.sort(e[ln < MIN], 1), axis=0)
skip = np.zeros(len(short), bool)


def collapse(sh):
    rep = np.arange(len(V))

    def root(x):
        while rep[x] != x:
            x = rep[x]
        return x
    for a, b in sh:
        ra, rb = root(a), root(b)
        if ra != rb:
            rep[rb] = ra
    for i in np.unique(sh):
        rep[i] = root(i)
    F2 = rep[F]
    keep = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 2] != F2[:, 0])
    F2 = F2[keep]
    e2 = np.sort(np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1)
    u, cnt = np.unique(e2[:, 0] * len(V) + e2[:, 1], return_counts=True)
    bad = u[cnt != 2]
    return rep, F2, keep, np.unique(np.r_[bad // len(V), bad % len(V)])


for it in range(20):
    rep, F2, keep, badv = collapse(short[~skip])
    if not len(badv):
        break
    # skip every short edge whose (collapsed) end lands on a bad vertex, then retry
    hit = np.isin(rep[short[:, 0]], badv) | np.isin(rep[short[:, 1]], badv)
    if not (hit & ~skip).any():
        raise SystemExit(f"cannot make it manifold: {len(badv)} bad vertices")
    skip |= hit
for k, val in list(z.items()):
    if k not in ("v", "f") and hasattr(val, "__len__") and len(val) == n:
        z[k] = val[keep]
used = np.unique(F2); m = -np.ones(len(V), np.int64); m[used] = np.arange(len(used))
z["v"] = V[used].astype(z["v"].dtype); z["f"] = m[F2].astype(z["f"].dtype)
np.savez(sys.argv[2], **z)
print(f"{sys.argv[1]}: {int((~skip).sum())} of {len(short)} micro edges < {MIN} mm collapsed ({int(skip.sum())} skipped: "
      f"would break the manifold), {n - len(F2)} faces dropped, edges all used twice")
