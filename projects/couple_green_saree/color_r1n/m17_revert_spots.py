"""revert li -> m label changes (parent = li face containing the m face centroid) inside balls around reported spots
(working frame).  Used on the bride temples: the m3 brow pass (field cut + unseen-face labelling) put skin streaks /
black wedges on the hairline next to the brow ends (hair_edge_score: li OK, m WARN).  usage: m17_revert_spots.py WHO
IN OUT R x,y,z [x,y,z ...]"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
import m_common as mc
WHO, IN, OUT, R = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
PTS = [np.array([float(t) for t in s.split(",")]) for s in sys.argv[5:]]
z0, _ = mc.load_li(WHO); z1, m1 = mc.load_m(WHO, IN)
V0, F0, L0 = z0["V"], z0["f"], z0["l"]; V1, F1, L1 = z1["V"], z1["f"], z1["l"].copy()
C1 = V1[F1].mean(1)
sel = np.zeros(len(F1), bool)
for P in PTS:
    sel |= np.linalg.norm(C1 - P, axis=1) < R
idx = np.flatnonzero(sel)
tr = cKDTree(V0[F0].mean(1)); _, nn = tr.query(C1[idx], k=12); par = np.full(len(idx), -1)
for k in range(12):
    t = nn[:, k]; A, B, C = V0[F0[t, 0]], V0[F0[t, 1]], V0[F0[t, 2]]; P = C1[idx]
    v0, v1, v2 = B - A, C - A, P - A
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 ** 2 + 1e-30; vv = (d11 * d20 - d01 * d21) / den; ww = (d00 * d21 - d01 * d20) / den; uu = 1 - vv - ww
    n = np.cross(v0, v1); dist = np.abs((v2 * n).sum(1)) / (np.linalg.norm(n, axis=1) + 1e-30)
    ins = (uu > -1e-4) & (vv > -1e-4) & (ww > -1e-4) & (dist < 1e-3) & (par < 0); par[ins] = t[ins]
miss = par < 0; par[miss] = nn[miss, 0]
ch = L1[idx] != L0[par]
_, ar = mc.r6.normals(V1, F1)
L1[idx[ch]] = L0[par[ch]]
info = dict(R=R, reverted_mm2=round(float(ar[idx[ch]].sum()), 4), faces=int(ch.sum()), parent_miss=int(miss.sum()))
z1["l"] = L1; mc.save_m(WHO, OUT, z1, m1)
print(json.dumps(info)); json.dump(info, open(mc.CHK / f"m17_revert_{WHO}_{OUT}.json", "w"))
