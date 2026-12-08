"""r1d G10: the 41-view sweep (edges/sweep_f_groom #5 #13 #23 #24) showed g3's relief-traced mala with white kurta
flecks INSIDE the gold (back of the neck) and spiky gold|white outlines between the beads (r1c's were smooth).
 1 mala zone = faces within 0.4 mm of g3's zone (work/groom_g3_zone.npy, mapped by centroid);
 2 white pieces < WMAX mm2 that touch only gold (whole-mesh components, never clipped) -> gold;
   gold pieces < GMAX mm2 that touch only white -> white;
 3 csmooth (couple r7 csmooth.smooth_line via r1c c4_spot) on the gold|white chains in balls along the zone (farthest
   point samples every 5 mm, r 3.2): a designed smooth outline; the gold faces (protected by g3) are unlocked.
usage: g10_mala.py in.npz in_prot.npy g3.npz g3_zone.npy out.npz"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1c"))
import c4_spot as C4  # noqa
WMAX = float(os.environ.get("WMAX", 0.6)); GMAX = float(os.environ.get("GMAX", 0.12))
SIG = float(os.environ.get("SIG", 0.35)); RB = float(os.environ.get("RB", 3.2))
# gold|white (kurta) always; GREEN=1 adds gold|green (the stole edge along the mala, r1d_mala.png: sawtooth)
PAIRS = [2] + ([4] if os.environ.get("GREEN") == "1" else [])
SKIP_FILL = os.environ.get("SKIP_FILL") == "1"
d = C4.load(sys.argv[1], sys.argv[2])
g3 = np.load(sys.argv[3]); zone3 = np.load(sys.argv[4]).astype(bool)
ZC = g3["v"][g3["f"][zone3]].mean(1)
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
C = V[F].mean(1); A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
lo, hi = ZC.min(0) - 1, ZC.max(0) + 1
box = np.all((C > lo) & (C < hi), 1)
zone = np.zeros(len(F), bool); bi = np.flatnonzero(box)
dz, _ = cKDTree(ZC).query(C[bi], distance_upper_bound=0.4); zone[bi[np.isfinite(dz)]] = True
e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1); fid = np.repeat(np.arange(len(F)), 3)
key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; s = ks[1:] == ks[:-1]
fa = fid[o][:-1][s]; fb = fid[o][1:][s]
info = {"zone_mm2": round(float(A[zone].sum()), 2)}
for (a, b, mx, nm) in (() if SKIP_FILL else ((2, 3, WMAX, "white_in_gold"), (3, 2, GMAX, "gold_in_white"))):
    same = L[fa] == L[fb]
    n, lab = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False)
    ar = np.bincount(lab, A, n); first = np.zeros(n, np.int64); first[lab] = L
    bad = np.zeros(n, bool); dd = ~same
    for x, y in ((fa[dd], fb[dd]), (fb[dd], fa[dd])):
        bad[lab[x][L[y] != b]] = True
    inz = np.zeros(n, bool); inz[lab[zone]] = True
    outz = np.zeros(n, bool); outz[lab[~zone]] = True
    ok = (first == a) & ~bad & inz & ~outz & (ar < mx)
    m = ok[lab] & ~d["cap"]
    L[m] = b; info[nm] = {"pieces": int(ok.sum()), "mm2": round(float(A[m].sum()), 3)}
d["l"] = L.astype(np.int16)
# ball centres along the zone (farthest point sampling, 5 mm)
pts = [ZC[np.argmax(ZC[:, 2])]]; dist = np.linalg.norm(ZC - pts[0], axis=1)
while dist.max() > 5.0:
    i = int(np.argmax(dist)); pts.append(ZC[i]); dist = np.minimum(dist, np.linalg.norm(ZC - ZC[i], axis=1))
spots = [{"id": f"mala_{k}", "p": [float(x) for x in p], "r": RB,
          "ops": [{"op": "csmooth", "a": 3, "b": b_, "sigma": SIG, "band": 0.4, "min_len": 0.6, "unlock": [3]}
                  for b_ in PAIRS]}
         for k, p in enumerate(pts)]
d, rep = C4.run(d, spots, log=lambda *a: None)
info["csmooth_spots"] = len(spots)
C4.save(sys.argv[5], sys.argv[5].replace(".npz", "_prot.npy"), d)
json.dump({"info": info, "spots": rep}, open(sys.argv[5] + ".json", "w"), indent=1, default=str); print(json.dumps(info))
