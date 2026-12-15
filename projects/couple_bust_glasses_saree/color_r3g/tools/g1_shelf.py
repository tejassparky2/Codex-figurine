"""r3g (owner: "Looks like skin colors on lashesh?"): the WHOLE sculpted upper lash shelf -> BLACK (r3f f2_fins inverted).  Fins are thin blades sticking out of the lid: a face is 'thin' when a ray
from its centroid inward (along -normal) leaves the mesh within THK mm.  Thin faces near each eye (ball RB mm, below the
brows: up < UPMAX mm in the face frame) form connected blades (face adjacency); every blade with BLACK on it (the 0.40 band) turns black
whole (no black-base / skin-tip fins); thick faces (the lid margin under the lash band) keep their colour.
usage: f2_fins.py IN.npz FRAMES.json WHO OUT.npz [--stats]"""
import sys, os, json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
from qa_az import render as RD  # noqa: E402
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
THK, RB, UPMAX, BMIN = E("THK", 0.25), E("RB", 3.8), E("UPMAX", 2.9), E("BMIN", 0.002)
z = dict(np.load(sys.argv[1])); fr = json.load(open(sys.argv[2]))[sys.argv[3]]
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); L0 = L.copy()
U = np.asarray(fr["up"], float); C = V[F].mean(1)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(n, axis=1); n /= np.maximum(2 * A, 1e-12)[:, None]
near = np.zeros(len(F), bool)
for k in ("l", "r"):
    e = np.asarray(fr[f"eye_{k}_3d"], float)
    near |= (np.linalg.norm(C - e, axis=1) < RB) & ((C - e) @ U < UPMAX)
cand = np.flatnonzero(near)
Em = RD.EmbreeIds(V, F)
prim, dist = Em.cast(C[cand] - 0.003 * n[cand], -n[cand])
thick = np.where(prim >= 0, dist, np.inf)
thin = cand[thick < THK]
if "--stats" in sys.argv:
    bk = L[cand] == 1
    print("black faces near eyes", bk.sum(), "thickness pct (5,25,50,75,95):", np.round(np.percentile(np.minimum(thick[bk], 9), [5, 25, 50, 75, 95]), 3))
# blades = connected components of thin faces (shared edges)
ix = np.full(len(F), -1); ix[thin] = np.arange(len(thin))
Ft = F[thin]; e = np.concatenate([Ft[:, [0, 1]], Ft[:, [1, 2]], Ft[:, [2, 0]]]); e.sort(1)
fid = np.tile(np.arange(len(thin)), 3)
key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
a, b = fid[o][:-1][same], fid[o][1:][same]
g = coo_matrix((np.ones(len(a)), (a, b)), shape=(len(thin), len(thin)))
nc, lab = connected_components(g, directed=False)
blk = np.bincount(lab, weights=A[thin] * (L[thin] == 1), minlength=nc)
tot = np.bincount(lab, weights=A[thin], minlength=nc)
fin = (blk > BMIN) & (tot > E("AMIN", 0.01))
to = thin[fin[lab] & (L[thin] == 0)]          # skin faces of the shelf only (white / iris stay)
info = {"thin_faces": int(len(thin)), "blades": int(nc), "fin_blades_with_black": int(fin.sum()),
        "skin_to_black_mm2": round(float(A[to].sum()), 3),
        "faces": int(len(to))}
L[to] = 1
z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[4], **z); np.save(sys.argv[4].replace(".npz", "_fins.npy"), to)
json.dump(info, open(sys.argv[4] + ".json", "w")); print(info)
