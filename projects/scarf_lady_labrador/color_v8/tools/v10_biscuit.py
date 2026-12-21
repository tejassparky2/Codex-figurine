"""v10_biscuit.py IN OUT : the fingertips that hold the biscuit were painted yellow (texture).  In a box round the hand: yellow faces
split into pieces by sharp clay creases (dihedral > CREASE deg); the biggest piece = the biscuit, every other yellow piece in the box ->
skin.  Plus: small yellow islands on the sweater (< 3 mm2, outside the scarf) -> blue."""
import sys, json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy()
C = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = np.linalg.norm(n, axis=1) / 2; n /= np.maximum(2 * A, 1e-12)[:, None]
BOX = (-4.0, 42.0, -60.0, -20.0, 76.0, 104.0); CREASE = 45.0
inb = (C[:, 0] > BOX[0]) & (C[:, 0] < BOX[1]) & (C[:, 1] > BOX[2]) & (C[:, 1] < BOX[3]) & (C[:, 2] > BOX[4]) & (C[:, 2] < BOX[5])
idx = np.flatnonzero(inb & (L == 4)); sub = F[idx]
e = np.concatenate([sub[:, [0, 1]], sub[:, [1, 2]], sub[:, [2, 0]]]); e.sort(1); fi = np.tile(np.arange(len(idx)), 3)
k = e[:, 0] * len(V) + e[:, 1]; o = np.argsort(k, kind="stable"); ks = k[o]; m = np.flatnonzero(ks[1:] == ks[:-1]); a, b = fi[o][m], fi[o][m + 1]
cosd = np.einsum("ij,ij->i", n[idx[a]], n[idx[b]]); keep = cosd > np.cos(np.radians(CREASE))
nc, cc = connected_components(coo_matrix((np.ones(keep.sum()), (a[keep], b[keep])), shape=(len(idx),) * 2), directed=False)
ar = np.bincount(cc, A[idx]); big = ar.argmax()
other = cc != big
# no crease between fingertip and biscuit on this clay: also ask the approved r8m model (same frame after v0 ICP) what is there
from scipy.spatial import cKDTree
o = np.load(str(__import__("pathlib").Path(__file__).resolve().parents[2] / "color_r8/work/final_r8m.npz"))
oc = o["v"][o["f"]].mean(1); ol = o["l"]
sk = cKDTree(oc[ol == 0]); ye = cKDTree(oc[ol == 4])
ds, _ = sk.query(C[idx], workers=-1); dy, _ = ye.query(C[idx], workers=-1)
fing = (ds < dy - 0.15) & (ds < 1.2)
other |= fing
# the biscuit is a flat bar: its biggest flat face (the mode of the area-weighted normals) and the opposite face bound it; yellow
# beyond those two planes = a finger (thumb on top, knuckles below)
Ci = C[idx]; ni = n[idx]; Ai = A[idx]
samp = np.random.default_rng(0).choice(len(ni), min(4000, len(ni)), replace=False)
score = [(Ai[(ni @ ni[s_]) > np.cos(np.radians(15))]).sum() for s_ in samp]
ub = ni[samp[int(np.argmax(score))]]
d = Ci @ ub
topf = (ni @ ub) > np.cos(np.radians(15)); botf = (ni @ ub) < -np.cos(np.radians(15))
dt = np.median(d[topf]); db = np.percentile(d[botf], 80)      # the knuckles below also face down: take the bar's own (upper) bottom
if dt < db: ub, dt, db, d = -ub, -db, -dt, -d
flat = np.abs(ni @ ub) > np.cos(np.radians(25))
outside = (d > dt + 0.55) | (d < db - 0.55) | (((d > dt + 0.15) | (d < db - 0.15)) & ~flat)
print("bar axis", np.round(ub, 2), "thickness mm", round(float(dt - db), 2), "outside the bar mm2", round(float(Ai[outside].sum()), 2))
other |= outside
L[idx[other]] = 0
print(json.dumps(dict(pieces=int(nc), biscuit_mm2=round(float(ar[big]), 1), to_skin_mm2=round(float(A[idx[other]].sum()), 2), by_r8m_mm2=round(float(A[idx[fing]].sum()), 2),
                      pieces_mm2=sorted([round(float(x), 2) for x in ar], reverse=True)[:8])))
# dog: pink ran up onto the upper lips beside the nose (above the biscuit top ~87.3): pink above z 88.2 -> cream
pk = (L == 7) & (C[:, 2] > 88.2); L[pk] = 6
print("dog upper-lip pink -> cream mm2", round(float(A[pk].sum()), 2))
z["l"] = L; np.savez(sys.argv[2], **z)
