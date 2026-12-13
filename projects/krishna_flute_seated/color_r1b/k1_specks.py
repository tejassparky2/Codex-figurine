"""r1b k1: the r1b cuts relabelled only faces the front camera saw, so hidden / grazing faces kept old labels:
skin pieces 45 -> 400 (340 < 0.5 mm2), black 25 -> 186 (hair_edge specks 42).  Merge every skin / black piece
< AMAX mm2 in the head (z > 70) into the neighbour label it shares the most edges with (skin <-> black only), except
inside the two eye windows (iris / lash designs); 3 passes.  in/out work/krishna_r1b.npz (copy krishna_r1b_pre_k1.npz)"""
import sys, json, os, shutil
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
AMAX = float(os.environ.get("AMAX", 0.5))
src = r.WB / "krishna_r1b.npz"; pre = r.WB / "krishna_r1b_pre_k1.npz"
if not pre.exists(): shutil.copy(src, pre)
z, V, F, L = r.load(pre); n = len(F); c = V[F].mean(1); A = r.job.areas(V, F); a, b, hh = r.abh(c)
s4 = json.load(open(r.R1 / "work/s4.json"))
eyez = np.zeros(n, bool)
for e in ("eye_l", "eye_r"):
    ia, ib = s4["eyes"][e]["iris_centre_ab"]; eyez |= (np.abs(a - ia) < 3.4) & (np.abs(b - ib) < 1.7) & (hh > -4)
fa, fb, _ = meshops.face_adjacency(F, len(V))
head = c[:, 2] > 70
tot = {0: 0.0, 1: 0.0}; npcs = 0
for it in range(3):
    same = L[fa] == L[fb]
    nc, cp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    ca = np.bincount(cp, A, nc); cl = np.zeros(nc, np.int64); cl[cp] = L
    d = ~same
    cnt = np.zeros((nc, 6)); np.add.at(cnt, (cp[fa[d]], L[fb[d]]), 1); np.add.at(cnt, (cp[fb[d]], L[fa[d]]), 1)
    inhead = np.zeros(nc, bool); np.logical_or.at(inhead, cp, head)
    ineye = np.zeros(nc, bool); np.logical_or.at(ineye, cp, eyez)
    tgt = np.argmax(cnt, 1)
    sel = (ca < AMAX) & np.isin(cl, [0, 1]) & inhead & ~ineye & np.isin(tgt, [0, 1]) & (tgt != cl) & (cnt.sum(1) > 0)
    if not sel.any(): break
    m = sel[cp]
    for k in (0, 1): tot[k] += float(A[m & (L == k)].sum())
    npcs += int(sel.sum())
    L[m] = tgt[cp[m]]
z["l"] = L.astype(np.uint8); np.savez(src, **z)
info = {"pieces_merged": npcs, "skin_to_black_mm2": round(tot[0], 3), "black_to_skin_mm2": round(tot[1], 3)}
json.dump(info, open(r.WB / "k1.json", "w"), indent=1); print(info)
