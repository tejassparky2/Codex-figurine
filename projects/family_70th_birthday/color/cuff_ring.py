"""Family 70th round 13 (owner circle r13-gm-6): a sleeve cuff is a FULL ring.  Grandma's gold cuffs stop short on the
inner side of the wrist, so skin shows between the cuff and the red sleeve (a skin wedge above the cuff).
For every gold cuff (gold component of grandma below CUFF_Z): the forearm axis = the smallest-variance direction of
the cuff's faces (a band is wide around the arm and short along it), the band's extent along the axis = the 2nd-98th
percentile of its faces.  Skin faces of grandma within the band's axial extent and within the band's radius + RAD_PAD
of the axis become gold; skin faces beyond the band on the sleeve side (up to SLEEVE_MM) within the same radius become
red.  The hand side is never touched.
usage: python cuff_ring.py in.npz out.npz
"""
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

CUFF_Z = 66.0
RAD_PAD = 1.0
SLEEVE_MM = 2.0
SKIN, RED, GOLD = 0, 6, 7

src, dst = sys.argv[1], sys.argv[2]
z = np.load(src)
V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
L = np.asarray(z["l"]).astype(np.int64).copy()
person = np.load(H / "person.npy").astype(int)[np.asarray(z["parent"])]
c = V[F].mean(1)
_, area = meshops.face_normals_areas(V, F)
gm = person == 1
gold = np.flatnonzero(gm & (L == GOLD) & (c[:, 2] < CUFF_Z))
fa, fb = meshops.face_adjacency(F, len(V))[:2]
isg = np.zeros(len(F), bool)
isg[gold] = True
e = isg[fa] & isg[fb]
n = len(F)
_, comp = connected_components(coo_matrix((np.ones(e.sum()), (fa[e], fb[e])), shape=(n, n)), directed=False)
cg = comp[gold]
for k in np.unique(cg):
    mem = gold[cg == k]
    if area[mem].sum() < 15:
        continue
    P = c[mem]
    c0 = np.average(P, axis=0, weights=area[mem])
    w, U = np.linalg.eigh(np.cov((P - c0).T, aweights=area[mem]))
    ax = U[:, 0]
    t = (P - c0) @ ax
    t_lo, t_hi = np.percentile(t, 2), np.percentile(t, 98)
    rad = np.linalg.norm((P - c0) - np.outer(t, ax), axis=1)
    r_band = np.percentile(rad, 95)
    # which side is the sleeve: red faces near the cuff
    near = gm & (np.linalg.norm(c - c0, axis=1) < r_band + 4)
    red = np.flatnonzero(near & (L == RED))
    side = np.sign(np.median((c[red] - c0) @ ax)) if len(red) else 0.0
    sk = np.flatnonzero(near & (L == SKIN))
    ts = (c[sk] - c0) @ ax
    rs = np.linalg.norm((c[sk] - c0) - np.outer(ts, ax), axis=1)
    on_arm = rs < r_band + RAD_PAD
    to_gold = sk[on_arm & (ts >= t_lo - 0.2) & (ts <= t_hi + 0.2)]
    beyond = (ts - t_hi) * side if side > 0 else (t_lo - ts) * -side
    to_red = sk[on_arm & (beyond > 0) & (beyond < SLEEVE_MM)] if side != 0 else sk[:0]
    L[to_gold] = GOLD
    L[to_red] = RED
    print(f"cuff {k}: {area[mem].sum():.1f} mm2 at {np.round(c0, 1)}, axis {np.round(ax, 2)}, band {t_hi - t_lo:.2f} mm "
          f"radius {r_band:.2f}; skin -> gold {area[to_gold].sum():.2f} mm2, skin -> red {area[to_red].sum():.2f} mm2")
out = {k: z[k] for k in z.files}
out["l"] = L.astype(z["l"].dtype)
np.savez(dst, **out)
print(f"wrote {dst}")
