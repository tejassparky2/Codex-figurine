# v14: copy of color_r7 islands.py restricted to islands of label FROM surrounded by TO: args IN box MAXA FROM TO [--fix OUT]
"""islands.py IN.npz [x0,x1,y0,y1,z0,z1] [MAXA=0.6] : small one-colour islands (edge-connected components) inside the box, with area and centre; used
for r7b's flecks at the hairline.  --fix OUT.npz : relabel every island under MAXA to the colour that surrounds it most (shared edges)."""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
a = [x for x in sys.argv[1:] if not x.startswith("--")]; fix = sys.argv[sys.argv.index("--fix") + 1] if "--fix" in sys.argv else None
if fix: a.remove(fix)
z = dict(np.load(a[0])); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); C = V[F].mean(1)
b = [float(v) for v in a[1].split(",")]; MAXA = float(a[2]) if len(a) > 2 else 0.6; ONLY_FROM = int(a[3]); ONLY_TO = int(a[4])
m = (C[:, 0] > b[0]) & (C[:, 0] < b[1]) & (C[:, 1] > b[2]) & (C[:, 1] < b[3]) & (C[:, 2] > b[4]) & (C[:, 2] < b[5]); idx = np.flatnonzero(m)
loc = np.full(len(F), -1); loc[idx] = np.arange(len(idx)); Fp = F[idx]
e = np.sort(np.concatenate([Fp[:, [0, 1]], Fp[:, [1, 2]], Fp[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(idx)), 3); key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; s = np.flatnonzero(ks[1:] == ks[:-1])
f1, f2 = fid[o][s], fid[o][s + 1]; Lp = L[idx]; same = Lp[f1] == Lp[f2]
nc, lab = connected_components(coo_matrix((np.ones(same.sum()), (f1[same], f2[same])), shape=(len(idx),) * 2), directed=False)
A = 0.5 * np.linalg.norm(np.cross(V[Fp[:, 1]] - V[Fp[:, 0]], V[Fp[:, 2]] - V[Fp[:, 0]]), axis=1); ar = np.bincount(lab, A, nc)
# neighbour colour votes per component (edges across components)
d = ~same; votes = {}
for c1, c2, l2 in zip(lab[f1[d]], lab[f2[d]], Lp[f2[d]]): votes.setdefault(c1, {}).setdefault(l2, 0); votes[c1][l2] += 1
for c1, c2, l1 in zip(lab[f2[d]], lab[f1[d]], Lp[f1[d]]): votes.setdefault(c1, {}).setdefault(l1, 0); votes[c1][l1] += 1
small = [c for c in range(nc) if ar[c] < MAXA and c in votes and Lp[lab == c][0] == ONLY_FROM and max(votes[c], key=votes[c].get) == ONLY_TO]; n = 0
for c in sorted(small, key=lambda c: -ar[c]):
    w = lab == c; to = max(votes[c], key=votes[c].get)
    if n < 40: print(f"island label {Lp[w][0]} -> surrounded by {to}: {ar[c]:.3f} mm2, {w.sum()} faces at {C[idx[w]].mean(0).round(2).tolist()}")
    n += 1
    if fix: L[idx[w]] = to
print(f"{len(small)} islands < {MAXA} mm2, total {sum(ar[c] for c in small):.3f} mm2")
if fix: z["l"] = L.astype(z["l"].dtype); np.savez(fix, **z)
