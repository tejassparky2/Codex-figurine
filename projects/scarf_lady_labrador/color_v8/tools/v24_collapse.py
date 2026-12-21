"""v24_collapse.py IN OUT IDS.npy r0,r1,c0,c1 [rings=3 iters=150] : collapse a thin overhanging clay blade (lash comb fin, lesson K2) that a
front-ray membrane cannot reach: the faces seen in a pick picture region (IDS.npy rows r0:r1, cols c0:c1) + `rings` vertex rings round
them are smoothed with uniform Laplace (outer ring fixed) until the blade lies on the surface; then each moved face takes the label of
the majority of its edge neighbours outside the blade (so no new colour edge is invented)."""
import sys, numpy as np
from scipy.sparse import coo_matrix, diags
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
ids = np.load(sys.argv[3]); r0, r1, c0, c1 = [int(t) for t in sys.argv[4].split(",")]
rings = int(sys.argv[5]) if len(sys.argv) > 5 else 3; iters = int(sys.argv[6]) if len(sys.argv) > 6 else 150
reg = ids[r0:r1, c0:c1]; f0 = np.unique(reg[reg >= 0])
vin = np.zeros(len(V), bool); vin[F[f0].ravel()] = True
# also every face that touches those vertices (the hidden back side of the blade shares its rim vertices)
for _ in range(rings):
    fm = vin[F].any(1); vin[F[fm].ravel()] = True
fm = vin[F].all(1); core = np.zeros(len(V), bool); core[F[fm].ravel()] = True
bnd = vin & ~core
vs = np.flatnonzero(vin); loc = -np.ones(len(V), np.int64); loc[vs] = np.arange(len(vs))
fs = np.flatnonzero(vin[F].all(1)); ff = loc[F[fs]]
e = np.concatenate([ff[:, [0, 1]], ff[:, [1, 2]], ff[:, [2, 0]]])
W = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(vs),) * 2).tocsr(); W = ((W + W.T) > 0).astype(float)
W = diags(1 / np.maximum(np.asarray(W.sum(1)).ravel(), 1)) @ W
P = V[vs].copy(); fix = bnd[vs]
for _ in range(iters):
    Q = W @ P; P[~fix] = Q[~fix]
mv = np.linalg.norm(P - V[vs], axis=1); V[vs] = P
print("blade faces", len(f0), "region verts", len(vs), "moved max", round(float(mv.max()), 3), "mean", round(float(mv[~fix].mean()), 3))
z["v"] = V.astype(np.float32); np.savez(sys.argv[2], **z)
