"""l2_flatten.py IN.npz FRAMES.json WHO OUT.npz [ITER=80] [LAM=0.5]: smooth the thin upper-lash blades of the sculpt.
The lash shelf is a blade 0.10-0.14 mm thick (thinner than a nozzle line) with a saw-tooth of spikes on its free edge.
Blade = connected thin faces (inward ray exits within THK mm) near an eye that carry lash black (as r3g g1_shelf.py).
Only vertices whose faces are ALL blade faces move (umbrella Laplacian, the rest of the mesh is fixed), so the mesh
keeps its faces and edges (watertight as before, no new holes); the spikes go first, the shelf gets a smooth edge.
Labels: every blade face black except white / iris faces (the whole shelf black by the clay)."""
import sys, os, json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
from qa_az import render as RD  # noqa: E402
THK, RB, UPMAX = float(os.environ.get("THK", 0.40)), 3.8, 2.9
ITER = int(sys.argv[5]) if len(sys.argv) > 5 else 80; LAM = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
z = dict(np.load(sys.argv[1])); fr = json.load(open(sys.argv[2]))[sys.argv[3]]
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); U = np.asarray(fr["up"], float); C = V[F].mean(1)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(n, axis=1); n /= np.maximum(2 * A, 1e-12)[:, None]
near = np.zeros(len(F), bool)
for k in ("l", "r"):
    e = np.asarray(fr[f"eye_{k}_3d"], float); near |= (np.linalg.norm(C - e, axis=1) < RB) & ((C - e) @ U < UPMAX)
cand = np.flatnonzero(near); prim, dist = RD.EmbreeIds(V, F).cast(C[cand] - 0.003 * n[cand], -n[cand])
thin = cand[np.where(prim >= 0, dist, np.inf) < THK]
Ft = F[thin]; e = np.sort(np.concatenate([Ft[:, [0, 1]], Ft[:, [1, 2]], Ft[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(thin)), 3)
key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]; a, b = fid[o][:-1][same], fid[o][1:][same]
nc, lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(thin),) * 2), directed=False)
blk = np.bincount(lab, weights=A[thin] * (L[thin] == 1), minlength=nc); tot = np.bincount(lab, weights=A[thin], minlength=nc)
blade = thin[((blk > 0.002) & (tot > 0.01))[lab]]
isb = np.zeros(len(F), bool); isb[blade] = True
cnt = np.bincount(F.ravel(), minlength=len(V)); cb = np.bincount(F[isb].ravel(), minlength=len(V)); mov = (cb > 0) & (cb == cnt)
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = E[mov[E[:, 0]] | mov[E[:, 1]]]
W = coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(len(V),) * 2).tocsr(); W.data[:] = 1
W = diags(1.0 / np.maximum(np.asarray(W.sum(1)).ravel(), 1)) @ W
P = V.copy()
if ITER <= 0:                      # full membrane: every moving vertex = the mean of its neighbours (blade folded onto its base)
    from scipy.sparse import identity
    from scipy.sparse.linalg import spsolve
    mi = np.flatnonzero(mov); fx = np.flatnonzero(~mov); Wm = W[mi]
    A_ = (identity(len(mi)) - Wm[:, mi]).tocsc(); B_ = Wm[:, fx] @ V[fx]
    P[mi] = np.stack([spsolve(A_, B_[:, i]) for i in range(3)], 1)
else:
    for _ in range(ITER):
        P[mov] += LAM * ((W @ P)[mov] - P[mov])
mv = np.linalg.norm(P - V, axis=1)
to = blade[(L[blade] == 0)]; L[to] = 1
z["v"] = P.astype(z["v"].dtype); z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[4], **z)
print(dict(blade_faces=int(len(blade)), blade_mm2=round(float(A[blade].sum()), 2), moved_vertices=int(mov.sum()), move_mm_p50=round(float(np.median(mv[mov])), 3), move_mm_max=round(float(mv.max()), 3), skin_to_black_mm2=round(float(A[to].sum()), 3), iters=ITER))
