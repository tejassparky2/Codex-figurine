"""m10: harmonic-field margin (dental-CAD margin line) for brow pads and the hair root.
In a corridor of +-W mm (edge-graph distance) round each black|skin edge (outside the eye zone and fixed faces):
solve the Laplace equation u on the corridor vertices with u = 1 on the black vertices at the corridor's inner rim and
u = 0 on the skin vertices at its outer rim; conductance per edge = exp(-k * valley_e) / len_e (low across curvature
valleys, so the potential drops there and the u = 0.5 isoline settles into the valley at the foot of the pad / hair
mass); one conforming cut along u = 0.5.
usage: m10_harmonic.py WHO [--inp npz] [--w 0.4] [--k 3] [--out npz]"""
import sys, json, time, argparse
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

ap = argparse.ArgumentParser()
ap.add_argument("who"); ap.add_argument("--inp"); ap.add_argument("--out")
ap.add_argument("--w", type=float, default=0.4); ap.add_argument("--k", type=float, default=3.0)
a = ap.parse_args()
who = a.who
t0 = time.time()
d = C.load(a.inp or C.X / f"base/{who}.npz")
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
nv = len(V)
fx = C.fixed_mask(d, who); ez = C.eye_zone(d, who, 2.4)
may = ~fx & ~ez & np.isin(L, [C.BLACK, C.SKIN])
fa, fb, e = C.face_adj(F, nv)
bd = may[fa] & may[fb] & (L[fa] != L[fb])
ev = np.zeros(nv, bool); ev[e[bd].ravel()] = True
D = C.gdist(V, F, ev, limit=a.w + 0.3)
mayv = C.region_vertices(F, nv, may) & ~C.region_vertices(F, nv, ~may)
blackv = C.region_vertices(F, nv, L == C.BLACK) & ~C.region_vertices(F, nv, L != C.BLACK)
skinv = C.region_vertices(F, nv, L == C.SKIN) & ~C.region_vertices(F, nv, L != C.SKIN)
corr = mayv & (D < a.w)
rim = (D >= a.w) & (D < a.w + 0.3)
b1 = rim & blackv; b0 = rim & skinv
valley, ridge, Hs = C.valley_strength(d)
vn = np.clip(valley / max(np.percentile(valley[valley > 0], 90), 1e-6), 0, 1)
E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; E = np.unique(np.sort(E, 1), axis=0)
ln = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) + 1e-6
w = np.exp(-a.k * (vn[E[:, 0]] + vn[E[:, 1]]) / 2) / ln
act = corr | b1 | b0
keep = act[E[:, 0]] & act[E[:, 1]]
E2 = E[keep]; w2 = w[keep]
W = coo_matrix((np.r_[w2, w2], (np.r_[E2[:, 0], E2[:, 1]], np.r_[E2[:, 1], E2[:, 0]])), shape=(nv, nv)).tocsr()
deg = np.asarray(W.sum(1)).ravel()
I = np.flatnonzero(corr & ~b1 & ~b0)
B = np.flatnonzero(b1 | b0)
ub = b1[B].astype(float)
Lap = (coo_matrix((deg, (np.arange(nv), np.arange(nv))), shape=(nv, nv)) - W).tocsr()
A = Lap[I][:, I]; rhs = -Lap[I][:, B] @ ub
# vertices of I with no path to any boundary give a singular system: regularise lightly toward 0.5
A = A + coo_matrix((np.full(len(I), 1e-9), (np.arange(len(I)), np.arange(len(I)))), shape=(len(I), len(I))).tocsr()
uI = spsolve(A.tocsc(), rhs + 1e-9 * 0.5)
u = np.full(nv, np.nan); u[I] = uI; u[B] = ub
s = np.where(np.isfinite(u), u - 0.5, np.nan)
cf = may & np.isfinite(s[F]).all(1)
d2, ncut = C.split_by_field(d, s, C.BLACK, C.SKIN, cf)
d2, npr = C.prune_islands(d2, labels=(C.SKIN, C.BLACK), max_mm2=0.5, keep=C.fixed_mask(d2, who))
ar = C.face_areas(V, F)
info = dict(w=a.w, k=a.k, corridor_v=int(corr.sum()), seeds_black=int(b1.sum()), seeds_skin=int(b0.sum()),
            cut_faces=ncut, pruned=npr, faces=len(d2["f"]), runtime_s=round(time.time() - t0, 1))
out = Path(a.out) if a.out else C.X / f"m10_harmonic/{who}.npz"
out.parent.mkdir(parents=True, exist_ok=True)
C.save(out, d2)
json.dump(info, open(out.with_suffix(".json"), "w"), indent=1)
print(who, info)
