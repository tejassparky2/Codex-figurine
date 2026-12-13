"""r1c c8 (row 6 leftovers), on work/krishna_r1c.npz -> work/krishna_r1c_p.npz:
1 R armlet: the green tongue on the armlet's inner side (0.25 mm2 within 14 mm of (-33,-4,62); gold 0.58 / skin 0.37 of
  its 1.5 mm neighbourhood, so c3's 0.6 majority missed it) -> gold.
2 anklet lining stub: gold faces on the SMOOTH hem lining next to the front anklet (clay: no bead there).  Shape mask =
  normal spread (1 - |area-weighted mean normal| within 0.5 mm) < SPREAD: beads and the ring tube are curved (spread
  > 0.05), the lining sheet is flat; smooth gold pieces >= 0.2 mm2 that touch yellow -> yellow."""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r, meshops
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
SPREAD = float(os.environ.get("SPREAD", 0.03))
z, V, F, L = r.load(r.WB / "krishna_r1c.npz"); n = len(F); A = r.job.areas(V, F); c = V[F].mean(1); N = r.fnorm(V, F)
info = {}
m1 = (np.linalg.norm(c - [-33, -4, 62], axis=1) < 14) & (L == r.GREEN)
L[m1] = r.GOLD; info["armlet_green_to_gold_mm2"] = round(float(A[m1].sum()), 3)
near = np.linalg.norm(c - [-12, -24, 15], axis=1) < 12
idx = np.flatnonzero(near); t = cKDTree(c[idx])
gi = np.flatnonzero(near & (L == r.GOLD))
sp = np.zeros(n)
for f, nb in zip(gi, t.query_ball_point(c[gi], 0.5)):
    j = idx[nb]; mn = (N[j] * A[j, None]).sum(0) / max(A[j].sum(), 1e-12); sp[f] = 1 - np.linalg.norm(mn)
smooth = np.zeros(n, bool); smooth[gi] = sp[gi] < SPREAD
fa, fb, _ = meshops.face_adjacency(F, len(V))
s_ = smooth[fa] & smooth[fb]
nc, cp = connected_components(coo_matrix((np.ones(s_.sum()), (fa[s_], fb[s_])), shape=(n, n)), directed=False)
ca = np.bincount(cp, A * smooth, nc)
ty = np.zeros(nc, bool); d = (L[fa] == r.YELLOW) & smooth[fb]; ty[cp[fb[d]]] = True; d = (L[fb] == r.YELLOW) & smooth[fa]; ty[cp[fa[d]]] = True
m2 = smooth & (ca[cp] >= 0.2) & ty[cp]
L[m2] = r.YELLOW; info["anklet_smooth_gold_to_yellow_mm2"] = round(float(A[m2].sum()), 3)
info["gold_near_anklet_mm2"] = round(float(A[near & (L == r.GOLD)].sum()), 2)
z["l"] = L.astype(np.uint8); np.savez(r.WB / "krishna_r1c_p.npz", **z)
json.dump(info, open(r.WB / "c8.json", "w"), indent=1); print(info)
