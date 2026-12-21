"""v11_islands_at.py IN OUT x,y,z,maxA[,LABELFROM] ... : one-colour pieces found on the WHOLE mesh (no box clipping), the ones under maxA mm2
whose centre lies within 1.5 mm of a given point (and of label LABELFROM if given) take the colour that surrounds them most."""
import sys, json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
C = V[F].mean(1); A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
pts = [[float(t) for t in s.split(",")] for s in sys.argv[3:]]
lo = np.min([p[:3] for p in pts], 0) - 8; hi = np.max([p[:3] for p in pts], 0) + 8
sel = np.flatnonzero(np.all((C > lo) & (C < hi), 1)); Fp = F[sel]
e = np.sort(np.concatenate([Fp[:, [0, 1]], Fp[:, [1, 2]], Fp[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(sel)), 3)
key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]; s = np.flatnonzero(ks[1:] == ks[:-1]); f1, f2 = fid[o][s], fid[o][s + 1]
Lp = L[sel]; same = Lp[f1] == Lp[f2]
nc, lab = connected_components(coo_matrix((np.ones(same.sum()), (f1[same], f2[same])), shape=(len(sel),) * 2), directed=False)
ar = np.bincount(lab, A[sel], nc); cen = np.stack([np.bincount(lab, A[sel] * C[sel, k], nc) for k in range(3)], 1) / np.maximum(ar, 1e-12)[:, None]
d = ~same; out = []
for p in pts:
    cand = np.flatnonzero((np.linalg.norm(cen - p[:3], axis=1) < 1.5) & (ar < p[3]))
    for c in cand:
        w = lab == c; lf = int(Lp[w][0])
        if len(p) > 4 and lf != int(p[4]): continue
        nb = np.concatenate([Lp[f2[d & (lab[f1] == c)]], Lp[f1[d & (lab[f2] == c)]]])
        if not len(nb): continue
        to = int(np.bincount(nb).argmax()); L[sel[w]] = to; out.append(dict(at=np.round(cen[c], 2).tolist(), mm2=round(float(ar[c]), 3), frm=lf, to=to))
print(json.dumps(out))
z["l"] = L.astype(np.int16); np.savez(sys.argv[2], **z)
