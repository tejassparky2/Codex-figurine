"""r7b_stubmem.py IN.npz OUT.npz [X_IN=-0.95]: her RIGHT eye, outer third only: the solid comb-tooth stubs left under the lash band (black saw-tooth at
L35 / L60 after r6c / r7) -> the r6 membrane (color_r6/tools/e1_membrane.py idea: patch interior vertices moved to the uniform-Laplace membrane over the
patch border; same triangles).  Patch = THIN faces (e0.thin_all, VT 1.2) in the eye frame box x < X_IN, between 0.7 mm under the lower margin and
0.05 mm over the upper margin, never eyeball faces (e0.eyeball); eyeball vertices are asserted fixed."""
import sys, os
os.environ.setdefault("VT", "1.2"); os.environ.setdefault("THK", "0.9")
import numpy as np
from scipy.sparse import coo_matrix, diags, identity
from scipy.sparse.linalg import spsolve
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/color_r6/tools")
import e0
XI = float(sys.argv[3]) if len(sys.argv) > 3 else -0.95
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); C = V[F].mean(1)
eyes = [np.asarray(e0.FR[f"eye_{k}_3d"], float) for k in ("l", "r")]; em = e0.RD.EmbreeIds(V, F)
thin = e0.thin_all(em, V, F, C, eyes); E = e0.Eye("l"); eye = e0.eyeball(E, V, F, L, C, thin)
xy, zz = E.xyz(C); up = E.upper[np.argsort(E.upper[:, 0])]; lo = E.lower[np.argsort(E.lower[:, 0])]
x0 = up[0, 0] - 0.6
box = (xy[:, 0] > x0) & (xy[:, 0] < XI) & (zz > -2.5) & (zz < 2.5)
box &= (xy[:, 1] < np.interp(xy[:, 0], up[:, 0], up[:, 1]) + 0.05) & (xy[:, 1] > np.interp(xy[:, 0], lo[:, 0], lo[:, 1]) - 0.7)
pt = box & thin & ~eye
cnt = np.bincount(F.ravel(), minlength=len(V)); cb = np.bincount(F[pt].ravel(), minlength=len(V)); mov = (cb > 0) & (cb == cnt)
ev = np.zeros(len(V), bool); ev[F[eye].ravel()] = True; mov &= ~ev
Eg = np.concatenate([F[pt][:, [0, 1]], F[pt][:, [1, 2]], F[pt][:, [2, 0]]])
W = coo_matrix((np.ones(2 * len(Eg)), (np.r_[Eg[:, 0], Eg[:, 1]], np.r_[Eg[:, 1], Eg[:, 0]])), shape=(len(V),) * 2).tocsr(); W.data[:] = 1
W = diags(1.0 / np.maximum(np.asarray(W.sum(1)).ravel(), 1)) @ W
mi = np.flatnonzero(mov); fx = np.flatnonzero(~mov); Wm = W[mi]; A_ = (identity(len(mi)) - Wm[:, mi]).tocsc(); B_ = Wm[:, fx] @ V[fx]
P = V.copy(); P[mi] = np.stack([spsolve(A_, B_[:, j]) for j in range(3)], 1)
a = lambda X: 0.5 * np.linalg.norm(np.cross(X[F[pt][:, 1]] - X[F[pt][:, 0]], X[F[pt][:, 2]] - X[F[pt][:, 0]]), axis=1)
mv = np.linalg.norm(P[mi] - V[mi], axis=1) if len(mi) else np.zeros(1)
print(f"patch {pt.sum()} faces {a(V).sum():.2f} -> {a(P).sum():.2f} mm2, moving vertices {len(mi)}, move median {np.median(mv):.3f} max {mv.max():.3f} mm, zero-area after {int((a(P) < 1e-10).sum())}, eyeball vertices moved {int((np.linalg.norm(P - V, axis=1)[ev] > 0).sum())}")
z["v"] = P.astype(z["v"].dtype); np.savez(sys.argv[2], **z); np.save(sys.argv[2].replace(".npz", "_patch.npy"), pt)
