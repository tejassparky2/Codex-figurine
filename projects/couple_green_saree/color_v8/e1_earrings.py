"""color_v8 e1: her earrings ALL gold (JOB.yaml jewellery gold; the texture left red stone dots < 0.5 mm2, a green fleck
and a skin-coloured bottom bead on the gold drops).  In a box round each ear (her face frame), every non-gold piece whose
border is >= ENC gold (an island inside the earring) and that sits on THIN solid (ray through the solid < THIN mm:
the drop is a plate, the neck/jaw are not) becomes gold.  Earlobe/ear skin touches skin, so it is never enclosed.
usage: e1_earrings.py in.npz out.npz"""
import sys, json
from pathlib import Path
H0 = Path(__file__).resolve().parent
sys.path.insert(0, str(H0))
import numpy as np, v8, meshops, trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ENC, THIN = 0.70, 2.6
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); per = z["person"]
o, R, U, N, D = v8.frame("bride")
c = V[F].mean(1); rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
nrm, area = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V))
EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
rep = {}
for side, sgn in (("L", -1), ("R", 1)):
    box = (per == 1) & (sgn * u > 5.0) & (sgn * u < 11.5) & (v > -15.0) & (v < -2.0) & (n > -15.5) & (n < -5.0)
    gold = box & (L == v8.GOLD)
    if gold.sum() == 0:
        continue
    total = 0.0; nch = 0
    for it in range(3):
        cand = box & (L != v8.GOLD)
        s = cand[fa] & cand[fb] & (L[fa] == L[fb])
        nc, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F),) * 2), directed=False)
        d = (L[fa] != L[fb]) | (cand[fa] != cand[fb])
        a_, b_ = fa[d], fb[d]
        rows = np.r_[a_, b_]; nbr = np.r_[b_, a_]; ln = np.r_[EL[d], EL[d]]
        k = cand[rows]
        border = np.bincount(cp[rows[k]], ln[k], nc)
        bgold = np.bincount(cp[rows[k]], ln[k] * (L[nbr[k]] == v8.GOLD), nc)
        frac = bgold / np.maximum(border, 1e-9)
        ca = np.bincount(cp, area * cand, nc)
        isl = cand & (frac[cp] >= ENC) & (ca[cp] < 25.0)
        if not isl.any():
            break
        # thin test on the island faces
        idx = np.flatnonzero(isl)
        tm = trimesh.Trimesh(V, F, process=False)
        org = c[idx] - nrm[idx] * 1e-3
        loc, ri, _ = tm.ray.intersects_location(org, -nrm[idx], multiple_hits=False)
        t = np.full(len(idx), np.inf); t[ri] = np.linalg.norm(loc - org[ri], axis=1)
        thin_piece = np.zeros(nc, bool)
        tp = np.bincount(cp[idx], (t < THIN) * area[idx], nc) / np.maximum(np.bincount(cp[idx], area[idx], nc), 1e-12)
        thin_piece = tp > 0.5
        ch = isl & thin_piece[cp]
        if not ch.any():
            break
        L[ch] = v8.GOLD; total += float(area[ch].sum()); nch += int(ch.sum())
    rep[side] = {"to_gold_mm2": round(total, 3), "faces": nch}
    print(side, rep[side])
z["l"] = L.astype(np.uint8)
pr = z["protect"].astype(bool)
np.savez(sys.argv[2], **z)
json.dump(rep, open(H0 / "work/e1.json", "w"), indent=1)
