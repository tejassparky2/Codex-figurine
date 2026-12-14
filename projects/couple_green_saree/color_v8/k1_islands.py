"""color_v8 k1 (stage 2, row 3): islands on the CLOTHES (below each chin): a same-label piece whose border is >= BORD of
one other label X is painted X when
  - it is skin inside white / green / red / gold and smaller than SKMAX mm2 (his 10 kurta skin islands in the contact
    zones under her arm, 0.8-26.6 mm2: c8 #9), or
  - it is any other non-gold label smaller than SMAX mm2 (specks).
Gold pieces (buttons, beads, borders) never change; protected faces never change; faces above the chin never change.
usage: k1_islands.py in.npz out.npz [report.json]   -> work/k1.json (every island: who, from, to, mm2, centre)"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, v8, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

SKMAX, SMAX, BORD, CHIN, SLIV = 30.0, 1.0, 0.90, 9.0, 0.12
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
c = V[F].mean(1); _, ar = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
hd = v8.heads()
body = np.zeros(len(F), bool)
for who, pid in (("groom", 0), ("bride", 1)):
    o = np.asarray(hd[who]["origin"]); U = np.asarray(hd[who]["up"])
    body |= (per == pid) & (((c - o) @ U) < -CHIN)
e = (L[fa] == L[fb]) & (per[fa] == per[fb])
n, cp = connected_components(coo_matrix((np.ones(e.sum()), (fa[e], fb[e])), shape=(len(F),) * 2), directed=False)
area = np.bincount(cp, ar, n)
bd = ~e & (per[fa] == per[fb])      # r2: the border counts this person's faces only (contact seams with the other person ignored)
lab_c = np.zeros(n, np.int64); lab_c[cp] = L
allbody = np.bincount(cp, (~body).astype(float), n) == 0
anyprot = np.bincount(cp, prot.astype(float), n) > 0
W = np.zeros((n, 8))
for (x, y) in ((fa[bd], fb[bd]), (fb[bd], fa[bd])):
    np.add.at(W, (cp[x], L[y]), EL[bd])
tot = W.sum(1); best = np.argmax(W, 1); frac = W[np.arange(n), best] / np.maximum(tot, 1e-12)
own = lab_c
ok = allbody & ~anyprot & (frac >= BORD) & (tot > 0) & (own != v8.GOLD) & (best != own)
ok &= ~((own == v8.WHITE) & (best == v8.GOLD))      # kurta seen between mala beads is real
ok &= ~((own == v8.SKIN) & (best == v8.GOLD))       # r3: skin ringed by gold (wrist between bangles, s2_k1_front.jpg) stays
ok &= ((own == v8.SKIN) & (area < SKMAX) & np.isin(best, [v8.WHITE, v8.GREEN, v8.RED, v8.GOLD])) | ((own != v8.SKIN) & (area < SMAX))
# r4: slivers (inner saree folds, triple junctions the border smoothing cannot move): mean width 2A/P < SLIV mm and
# area < SMAX take the longest-border neighbour, whatever its share (unprintable under the 0.4 mm nozzle anyway)
per_len = np.bincount(cp[np.r_[fa[bd], fb[bd]]], np.r_[EL[bd], EL[bd]], n)
sliv = allbody & ~anyprot & (area < SMAX) & (2 * area / np.maximum(per_len, 1e-12) < SLIV) & (tot > 0) & (best != own)
ok |= sliv
sel = np.flatnonzero(ok)
newL = L.copy()
m = np.isin(cp, sel)
newL[m] = best[cp[m]]
rep = []
cs = np.zeros((n, 3)); np.add.at(cs, cp, c * ar[:, None]); cs /= np.maximum(area[:, None], 1e-12)
for k in sel[np.argsort(-area[sel])]:
    pid = int(per[np.flatnonzero(cp == k)[0]]) if area[k] > 0.5 else -1
    rep.append({"from": v8.NAMES[own[k]], "to": v8.NAMES[best[k]], "mm2": round(float(area[k]), 3),
                "centre": [round(float(x), 1) for x in cs[k]]})
big = [r for r in rep if r["mm2"] >= 0.5]
print("islands changed", len(rep), "total mm2", round(float(ar[m].sum()), 3), "of which >= 0.5 mm2:", len(big))
for r in big[:25]:
    print("  ", r)
z["l"] = newL.astype(z["l"].dtype)
np.savez(sys.argv[2], **z)
json.dump(rep, open(sys.argv[3] if len(sys.argv) > 3 else H / "work/k1.json", "w"), indent=1)
