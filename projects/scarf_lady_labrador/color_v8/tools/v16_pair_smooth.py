"""v16_pair_smooth.py IN OUT A B x0,x1,y0,y1,z0,z1 [sigma_mm=0.5] : smooth the A|B colour boundary (e.g. scarf stripes) inside a box:
vertex indicator (+1 A faces, -1 B faces) diffused over the surface (~sigma mm), boundary CUT at 0 (face_trace.cut_split), A/B faces
in a 2 mm band relabelled by the sign.  Other colours untouched; protected faces untouched."""
import sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix, diags
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import face_trace as FT
z = dict(np.load(sys.argv[1])); A_, B_ = int(sys.argv[3]), int(sys.argv[4]); bx = [float(t) for t in sys.argv[5].split(",")]
SIG = float(sys.argv[6]) if len(sys.argv) > 6 and not sys.argv[6].startswith("--") else 0.5
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
fa = [k for k in z if k not in ("v", "f", "l") and len(z[k]) == len(F)]; ex = {k: z[k] for k in fa}
pr = ex.get("protect", np.zeros(len(F), bool)).astype(bool)
if "--all" in sys.argv: pr = np.zeros(len(F), bool)   # designed shapes: smooth their face-level teeth too
C = V[F].mean(1); inb = (C[:, 0] > bx[0]) & (C[:, 0] < bx[1]) & (C[:, 1] > bx[2]) & (C[:, 1] < bx[3]) & (C[:, 2] > bx[4]) & (C[:, 2] < bx[5])
ab = inb & np.isin(L, [A_, B_]) & ~pr
# band: faces within 2 mm of an A-B vertex
va = np.zeros(len(V), bool); vb = np.zeros(len(V), bool); va[F[ab & (L == A_)].ravel()] = True; vb[F[ab & (L == B_)].ravel()] = True
bv = va & vb
from scipy.spatial import cKDTree
if not bv.any(): print("no boundary"); np.savez(sys.argv[2], **z); sys.exit()
d = cKDTree(V[bv]).query(C[ab], distance_upper_bound=2.5)[0]
band = np.flatnonzero(ab)[d < 2.0]
vs, inv = np.unique(F[band], return_inverse=True); ff = inv.reshape(-1, 3)
# area-weighted Gaussian blur IN SPACE (mesh density near old cuts is extreme, graph diffusion barely moved them):
# face indicator (+1 A / -1 B) binned in 0.04 mm voxels, then each band vertex = Gaussian(sigma) mean of the voxels within 2.5 sigma
Af = 0.5 * np.linalg.norm(np.cross(V[F[band, 1]] - V[F[band, 0]], V[F[band, 2]] - V[F[band, 0]]), axis=1)
ind = np.where(L[band] == A_, 1.0, -1.0); q = np.floor(C[band] / 0.04).astype(np.int64)
key, kinv = np.unique(q, axis=0, return_inverse=True); kinv = kinv.ravel()
wa = np.bincount(kinv, Af); wi = np.bincount(kinv, Af * ind); pc = np.zeros((len(key), 3))
for k in range(3): pc[:, k] = np.bincount(kinv, Af * C[band, k]) / np.maximum(wa, 1e-15)
tree = cKDTree(pc); P = V[vs]; s = np.zeros(len(vs)); h = 0.0; it = 0
for a in range(0, len(vs), 20000):
    nb = tree.query_ball_point(P[a:a + 20000], 2.5 * SIG)
    for r, lst in enumerate(nb):
        if not lst: continue
        lst = np.asarray(lst); w = wa[lst] * np.exp(-((pc[lst] - P[a + r]) ** 2).sum(1) / (2 * SIG * SIG)); s[a + r] = (w * wi[lst] / np.maximum(wa[lst], 1e-15)).sum() / max(w.sum(), 1e-15)
fld = np.full(len(V), np.nan); fld[vs] = s
arrs = [L] + [ex[k] for k in fa]
V2, F2, arrs, n = FT.cut_split(V, F, fld, arrs); L = arrs[0]; [ex.__setitem__(k, a) for k, a in zip(fa, arrs[1:])]
fl = np.full(len(V2), np.nan); fl[:len(fld)] = fld; fl[len(fld):] = 0.0
C2 = V2[F2].mean(1); inb2 = (C2[:, 0] > bx[0]) & (C2[:, 0] < bx[1]) & (C2[:, 1] > bx[2]) & (C2[:, 1] < bx[3]) & (C2[:, 2] > bx[4]) & (C2[:, 2] < bx[5])
fv = fl[F2]; fv = np.where(np.abs(fv) < 1e-12, np.nan, fv); m = np.nanmean(fv, 1)
pr2 = ex.get("protect", np.zeros(len(F2), bool)).astype(bool)
if "--all" in sys.argv: pr2 = np.zeros(len(F2), bool)
tgt = inb2 & np.isin(L, [A_, B_]) & np.isfinite(m) & ~pr2
new = np.where(m > 0, A_, B_).astype(np.int16); ch = tgt & (new != L)
L[tgt] = new[tgt]
print(f"pair {A_}|{B_}: h {h:.3f} mm, {it} iters, cut {n} faces, relabelled {int(ch.sum())}")
np.savez(sys.argv[2], v=V2.astype(np.float32), f=F2.astype(np.int32), l=L, **ex)
