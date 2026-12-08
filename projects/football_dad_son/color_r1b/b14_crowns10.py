"""b14: boy's crowns to the clay outline (owner 2026-12-08: "trace the clay geometry and color", circled the upper crowns).
At a 10 deg concave crease the clay splits into one piece per crown (b13 used 15 deg: upper crowns merged with the gum).
1. crease-10 pieces in the front arc (mean y < YIN) with area < AMAX and white >= FMIN -> all white (crown tops, sides)
1b. white in big gum/lip pieces (< 15 % white) -> skin (spikes past the crown crease)
2. small skin pieces (< GAPMAX mm2) whose shared edges are >= 70 % with white -> white (interdental gaps between crowns)
TRIED + DROPPED: a 75 % vertex-ring majority pass (57 flips) bridged white across the gum between the rows (e35 view).
usage: b14_crowns10.py in.npz out.npz"""
import sys, json, numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
CREASE, AMAX, FMIN, YIN, GAPMAX, SPILL = 10.0, 6.0, 0.40, -32.5, 0.6, 0.15
z = dict(np.load(sys.argv[1])); V = z['v'].astype(float); F = z['f'].astype(np.int64); L = z['l'].astype(int).copy()
C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(N, axis=1)
N /= np.maximum(2 * A, 1e-12)[:, None]
box = (C[:, 0] > 12.5) & (C[:, 0] < 26.5) & (C[:, 1] > -40) & (C[:, 1] < -25) & (C[:, 2] > 121.5) & (C[:, 2] < 129.5)
ids = np.nonzero(box)[0]; loc = -np.ones(len(F), np.int64); loc[ids] = np.arange(len(ids)); Fs = F[ids]
E = np.sort(np.concatenate([Fs[:, [0, 1]], Fs[:, [1, 2]], Fs[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(ids)), 3)
o = np.lexsort((E[:, 1], E[:, 0])); E = E[o]; fid = fid[o]; same = (E[1:] == E[:-1]).all(1)
fa = ids[fid[:-1][same]]; fb = ids[fid[1:][same]]; el = np.linalg.norm(V[E[:-1][same][:, 0]] - V[E[:-1][same][:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip((N[fa] * N[fb]).sum(1), -1, 1)))
conc = (((C[fb] - C[fa]) * N[fa]).sum(1) > 0) | (((C[fa] - C[fb]) * N[fb]).sum(1) > 0)
ok = ~(conc & (ang > CREASE))
G = sp.coo_matrix((np.ones(ok.sum() * 2), (np.r_[loc[fa[ok]], loc[fb[ok]]], np.r_[loc[fb[ok]], loc[fa[ok]]])), shape=(len(ids),) * 2)
n, cc = connected_components(G, directed=False)
ar = np.bincount(cc, weights=A[ids], minlength=n); wa = np.bincount(cc, weights=A[ids] * (L[ids] == 2), minlength=n)
my = np.bincount(cc, weights=A[ids] * C[ids, 1], minlength=n) / np.maximum(ar, 1e-12)
fill = (ar < AMAX) & (wa / np.maximum(ar, 1e-12) >= FMIN) & (wa < ar * 0.999) & (my < YIN)
m = fill[cc] & (L[ids] != 2); add1 = float(A[ids][m].sum()); L[ids[m]] = 2
# 1b. white spikes spilled onto gum/lip pieces (big pieces, < SPILL white) -> skin: the crown ends at its crease
spill = (ar >= AMAX) & (wa / np.maximum(ar, 1e-12) < SPILL)
m = spill[cc] & (L[ids] == 2); cut1 = float(A[ids][m].sum()); L[ids[m]] = 0
# 2. interdental gaps: skin pieces (label components inside the box) mostly bordered by white
sk = L[ids] == 0; e_s = sk[loc[fa]] & sk[loc[fb]]
G2 = sp.coo_matrix((np.ones(e_s.sum() * 2), (np.r_[loc[fa[e_s]], loc[fb[e_s]]], np.r_[loc[fb[e_s]], loc[fa[e_s]]])), shape=(len(ids),) * 2)
n2, c2 = connected_components(G2, directed=False)
a2 = np.bincount(c2, weights=A[ids] * sk, minlength=n2)
bw = np.zeros(n2); bt = np.zeros(n2)
for x, y in ((fa, fb), (fb, fa)):
    s = sk[loc[x]] & ~sk[loc[y]]; bt += np.bincount(c2[loc[x[s]]], weights=el[s], minlength=n2)
    s2 = s & (L[y] == 2); bw += np.bincount(c2[loc[x[s2]]], weights=el[s2], minlength=n2)
my2 = np.bincount(c2, weights=A[ids] * C[ids, 1] * sk, minlength=n2) / np.maximum(a2, 1e-12)
gap = (a2 > 0) & (a2 < GAPMAX) & (bw >= 0.7 * np.maximum(bt, 1e-12)) & (my2 < YIN)
m2 = gap[c2] & sk; add2 = float(A[ids][m2].sum()); L[ids[m2]] = 2
z['l'] = L.astype(z['l'].dtype); np.savez(sys.argv[2], **z)
print(json.dumps({'crowns_filled': int(fill.sum()), 'crown_skin_to_white_mm2': round(add1, 3), 'spill_white_to_skin_mm2': round(cut1, 3),
                  'gaps_filled': int(gap.sum()), 'gap_skin_to_white_mm2': round(add2, 3)}))
