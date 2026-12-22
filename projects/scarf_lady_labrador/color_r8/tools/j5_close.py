"""j5_close.py IN.npz OUT.npz [R=0.15; 0 = no closing] : r8j, the beach-couple c_fix.py closing() on her brows: black grows over skin gaps narrower than 2 R
(the V notch on her right brow top), inside the two brow boxes of her face frame only; then one-colour specks < MAXA mm2 in the head
(r < 26 mm of the face origin, eyes excluded) take the colour round them (c_fix specks, edge-connected)."""
import sys, os, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
R = float(sys.argv[3]) if len(sys.argv) > 3 else 0.15; MAXA = float(os.environ.get("MAXA", 0.06))
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy(); L0 = L.copy()
C = V[F].mean(1); A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
o, eu, ev, en = fgrid.frame(); q = C - o; u, v, h = q @ eu, q @ ev, q @ en; r = np.linalg.norm(q, axis=1)
def closing(i, r, c=1, other=0):
    P = C[i]; a = L[i] == c; s = np.flatnonzero(~a); d = cKDTree(P[a]).query(P[s], distance_upper_bound=r)[0]; g = a.copy(); g[s[np.isfinite(d)]] = True
    far = cKDTree(P[~g]).query(P[g])[0]; k = np.flatnonzero(g)[far > r]; n = i[k[(L[i[k]] == other)]]; L[n] = c; return A[n].sum()
for nm, m in () if R <= 0 else (("her right brow", (u > -11.8) & (u < -0.6)), ("her left brow", (u > 2.2) & (u < 11.6))):
    br = np.flatnonzero(m & (v > 1.0) & (v < 5.2) & (h > -3) & (r < 16)); print(nm, "gaps closed mm2", round(float(closing(br, R)), 4))
EYES = ((-4.89, 0.05), (6.81, 0.50)); eye = np.any([(np.abs(u - a) < 3.9) & (v > b - 2.0) & (v < b + 1.25) for a, b in EYES], 0)
idx = np.flatnonzero((r < 26) & ~eye); loc = np.full(len(F), -1); loc[idx] = np.arange(len(idx)); Fp = F[idx]
e = np.sort(np.concatenate([Fp[:, [0, 1]], Fp[:, [1, 2]], Fp[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(idx)), 3); key = e[:, 0] * (len(V) + 1) + e[:, 1]; oo = np.argsort(key); ks = key[oo]; s = np.flatnonzero(ks[1:] == ks[:-1])
a, b = fid[oo][s], fid[oo][s + 1]; tot = 0
for it in range(4):
    Li = L[idx]; m = Li[a] == Li[b]; n, cc = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(idx),) * 2), directed=False)
    ar = np.bincount(cc, A[idx], n); sm = ar[cc] < MAXA
    if not sm.any(): break
    qd = Li[a] != Li[b]; B = np.zeros((n, 16)); np.add.at(B, (cc[a[qd]], Li[b[qd]]), 1); np.add.at(B, (cc[b[qd]], Li[a[qd]]), 1)
    new = B.argmax(1)[cc]; ch = sm & (B.sum(1)[cc] > 0) & (new != Li)
    if not ch.any(): break
    tot += A[idx[ch]].sum(); L[idx[ch]] = new[ch]
print("specks merged mm2", round(float(tot), 4), "faces", int((L != L0).sum()))
z["l"] = L; np.savez(sys.argv[2], **z)
