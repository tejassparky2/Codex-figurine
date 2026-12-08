"""color_r1 s9e: enclosed colour islands left after s9 (listed 2026-12-08 on the final mesh, check3/islands.png):
skin specks on the dad's shorts next to his front hand (2.09 / 1.11 / 0.92 mm2), a blue mark on his shin skin
(1.90), white on his floor knee (1.43) and on the boy's arm (1.82), skin on the back boot (0.83) and the boy's
collar (0.63), white on the back sole (0.51); plus pieces < 1.0 mm2 with >= 80 % of their border on one colour (the
boy's sleeve-cuff blue sliver).  Each takes the colour around it.  Never: protected faces, the heads (dad z > 126,
boy z > 118, intake frame), skin pieces >= 2.2 mm2 (the dad's fingertip on the boy's shoulder is 2.66 and real).
Gate autocheck after the first s9e (check4): two merges were wrong and are skipped now (the skin piece at
(-39.2,-24.7,56.3) is the dad's fingertip on his shorts, autocheck then saw a blue strand on the hand; the white piece
at (-22.9,-12.1,2.6) belongs to the white boot at the floor knee); two islands it still flagged are merged by point:
orange in the boy's sleeve-cuff blue (57.6,-15.6,96.3) and white in the dad's back sock (-33.1,49.5,40.1) -> blue.
usage: s9e_islands.py in.npz out.npz turn_deg"""
import sys, json
sys.path.insert(0, "scripts")
import numpy as np, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = dict(np.load(sys.argv[1])); turn = float(sys.argv[3])
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); pr = z["protect"].astype(bool)
P = z["person"]
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn)); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
cw = V[F].mean(1) @ Rz.T + np.array([0, 0, 1.0])
head = ((P == 0) & (cw[:, 2] > 126)) | ((P == 1) & (cw[:, 2] > 118))
_, A = meshops.face_normals_areas(V, F); fa, fb, ev = meshops.face_adjacency(F, len(V))
el = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
same = L[fa] == L[fb]
n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))), directed=False)
ar = np.bincount(comp, A, n); lab = np.zeros(n, np.int64); lab[comp] = L
bad = np.bincount(comp, (pr | head).astype(float), n) > 0
d = ~same
W = np.zeros((n, 5))
np.add.at(W, (comp[fa[d]], L[fb[d]]), el[d]); np.add.at(W, (comp[fb[d]], L[fa[d]]), el[d])
tot = W.sum(1); best = W.argmax(1); share = np.where(tot > 0, W.max(1) / np.maximum(tot, 1e-12), 0)
cand = ~bad & (tot > 0) & (((share > 0.999) & (ar < 2.2)) | ((share >= 0.8) & (ar < 1.0)))
SKIP = np.array([[-39.2, -24.7, 56.3]])   # (-22.9,-12.1,2.6) knee-underside white is merged again (check5/spot3.png: white slivers on the knee rim seen from the front); its plate contact is declared
FORCE = []   # v1 4->3 / 2->3 notched the cuff band and the sock edge (check4/forced.png); v2 3->4 / 3->2 found ~no faces: the two view islands are fixed in image space by s9f_spotfix.py
cc = np.zeros((n, 3)); np.add.at(cc, comp, cw * A[:, None]); cc /= np.maximum(ar, 1e-12)[:, None]
for sp in SKIP:
    cand &= np.linalg.norm(cc - sp, axis=1) > 1.5
from scipy.spatial import cKDTree
tr = cKDTree(cw)
forced = []
for pt, fr_, to, rad in FORCE:                     # the view island is a few faces of a big region: faces of `from`
    near = np.array(tr.query_ball_point(pt, rad), int)          # within rad mm of the finding take `to`
    near = near[(L[near] == fr_) & ~pr[near] & ~head[near]]
    forced.append({"at": pt, "faces": int(len(near)), "mm2": round(float(A[near].sum()), 3)})
    L[near] = to
N = "skin black white blue orange".split()
out = []
for k in np.flatnonzero(cand):
    m = comp == k
    out.append({"from": N[lab[k]], "to": N[best[k]], "mm2": round(float(ar[k]), 3), "share": round(float(share[k]), 2),
                "at_intake": cw[m].mean(0).round(1).tolist()})
    L[m] = best[k]
z["l"] = L.astype(np.uint8); np.savez(sys.argv[2], **z)
info = {"forced": forced, "merged": len(out), "mm2": round(sum(o["mm2"] for o in out), 2), "pieces": sorted(out, key=lambda o: -o["mm2"])[:40]}
print(json.dumps({k: info[k] for k in ("forced", "merged", "mm2")})); json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1)
