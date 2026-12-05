"""Test the Nov repo's leak_fix idea (crease fraction) on a part npz, numpy only (no trimesh).
For every connected one-colour region <= max_area: border length, share of the border on a sculpted edge
(dihedral > crease_deg), main neighbour share. Then compare with the gate's autocheck findings.
usage: crease_leaks.py part.npz autocheck.json [crease_deg ...]
"""
import sys, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

z = np.load(sys.argv[1]); V, F, L = z["v"], z["f"], z["l"].astype(np.int64)
ac = json.load(open(sys.argv[2]))["rounds"][-1]
degs = [float(x) for x in sys.argv[3:]] or [22.0]
T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(n, axis=1); N = n / np.maximum(A, 1e-12)[:, None]; A /= 2
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); fid = np.tile(np.arange(len(F)), 3)
E.sort(1); key = E[:, 0].astype(np.int64) * len(V) + E[:, 1]
o = np.argsort(key, kind="stable"); ks = key[o]
same_next = ks[1:] == ks[:-1]
i = np.nonzero(same_next)[0]
fa, fb = fid[o[i]], fid[o[i + 1]]; ed = E[o[i]]
elen = np.linalg.norm(V[ed[:, 0]] - V[ed[:, 1]], axis=1)
cosd = (N[fa] * N[fb]).sum(1)
same = L[fa] == L[fb]
nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False)
area = np.bincount(comp, weights=A, minlength=nc)
C = T.mean(1); cent = np.zeros((nc, 3)); np.add.at(cent, comp, C * A[:, None]); cent /= np.maximum(area, 1e-12)[:, None]
b = ~same; k = L.max() + 1
border = np.zeros((nc, k)); tot = np.zeros(nc)
for x, y in ((fa[b], fb[b]), (fb[b], fa[b])):
    np.add.at(border, (comp[x], L[y]), elen[b]); np.add.at(tot, comp[x], elen[b])
share = border.max(1) / np.maximum(tot, 1e-12)
small = (area <= 60) & (tot > 0)
acp = np.array([f["at"] for f in ac]); aca = np.array([f["area_mm2"] for f in ac])
big = aca >= 0.1
print(f"{sys.argv[1]}: {len(F):,} faces, {nc:,} colour regions, {small.sum():,} <= 60 mm2; autocheck findings {len(ac)} "
      f"({big.sum()} >= 0.1 mm2)")
for deg in degs:
    cr = cosd < np.cos(np.radians(deg))
    cl = np.zeros(nc)
    for x in (fa[b], fb[b]):
        np.add.at(cl, comp[x], elen[b] * cr[b])
    cfrac = cl / np.maximum(tot, 1e-12) / 2 * 2  # each border edge counted once per side
    cfrac = np.zeros(nc); cfrac[:] = 0
    clen = np.zeros(nc); np.add.at(clen, comp[fa[b]], elen[b] * cr[b]); np.add.at(clen, comp[fb[b]], elen[b] * cr[b])
    cfrac = clen / np.maximum(tot, 1e-12)
    leak = small & (cfrac <= 0.35) & (share >= 0.6)
    lc = cent[leak]
    d_ac = cKDTree(lc).query(acp[big], distance_upper_bound=1.0)[0] if leak.any() else np.full(big.sum(), np.inf)
    hit = np.isfinite(d_ac)
    d_l = cKDTree(acp[big]).query(lc, distance_upper_bound=1.0)[0] if big.any() and leak.any() else np.full(leak.sum(), np.inf)
    print(f"  crease {deg:4.0f} deg: flagged {leak.sum():5d} regions ({area[leak].sum():.1f} mm2); autocheck >= 0.1 mm2 "
          f"findings it also flags {hit.sum()}/{big.sum()}; flagged with no autocheck finding within 1 mm "
          f"{np.isinf(d_l).sum()} ({area[leak][np.isinf(d_l)].sum():.1f} mm2)")
    for f, h in zip([f for f, g in zip(ac, big) if g], hit):
        if f["area_mm2"] >= 0.5:
            j = np.argmin(np.linalg.norm(cent - np.array(f["at"]), axis=1))
            print(f"    autocheck {f['kind']:6s} {f['area_mm2']:.2f} at {f['at']}: flagged={bool(h)}  nearest region "
                  f"{area[j]:.2f} mm2, crease share {cfrac[j]:.2f}")
