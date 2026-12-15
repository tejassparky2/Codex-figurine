"""r3d: skin islands ENCLOSED by black in the groom's beard (every neighbour face black) up to AMAX mm2 -> black.
usage: d5_islands.py IN.npz FRAMES.json OUT.npz"""
import sys, os, json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "projects/couple_gown_sherwani/color_r6"))
import r6  # noqa: E402
AMAX = float(os.environ.get("AMAX", 3.0))
z = dict(np.load(sys.argv[1])); fr = json.load(open(sys.argv[2]))["groom"]
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
o, R, U = (np.asarray(fr[k], float) for k in ("origin", "right", "up"))
q = V[F].mean(1) - o
zone = (q @ U < -4.5) & (q @ U > -26) & (np.abs(q @ R) < 18)
_, A = r6.normals(V, F)
fa, fb = r6.adjacency(F)
sk = zone & (L == 0)
e = sk[fa] & sk[fb]
n = len(F)
g = coo_matrix((np.ones(e.sum()), (fa[e], fb[e])), shape=(n, n))
_, comp = connected_components(g, directed=False)
cs = comp[sk]; ids = np.flatnonzero(sk)
area = np.bincount(cs, weights=A[ids], minlength=comp.max() + 1)
# neighbours of other labels
m1 = sk[fa] & ~sk[fb]; m2 = sk[fb] & ~sk[fa]
nb_face = np.r_[fa[m1], fb[m2]]; nb_lab = np.r_[L[fb[m1]], L[fa[m2]]]; nb_zone = np.r_[zone[fb[m1]], zone[fa[m2]]]
c_of = comp[nb_face]
bad = np.zeros(comp.max() + 1, bool); np.logical_or.at(bad, c_of, (nb_lab != 1) | ~nb_zone)
good = (area < AMAX) & ~bad
hit = ids[good[cs]]
L[hit] = 1
z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[3], **z)
info = {"islands": int(len(np.unique(comp[hit]))), "mm2": round(float(A[hit].sum()), 3)}
json.dump(info, open(sys.argv[3] + ".json", "w")); print(info)
