"""p7_piecevote.py PRED.npz OUT.npz [--groove -0.9] [--amin 0.5] [--amax 400] [--share 0.6]
Experiment (2026-12-18, semi-real test suggestion): split the mesh at sculpted grooves (edge curvature ke < groove, 1/mm), and give every closed
piece between grooves whose area is in [amin, amax] mm2 the ONE colour that covers >= share of it.  Pieces bigger than amax (a whole dress) and
pieces with no clear majority are left alone."""
import sys, argparse, time
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
R = "C:/Users/tejas/Documents/figurines"; sys.path[:0] = [R + "/scripts/qa", R + "/scripts", R]
import clay_lines as CL
from qa_az.core import Part
ap = argparse.ArgumentParser(); ap.add_argument("pred"); ap.add_argument("out")
ap.add_argument("--groove", type=float, default=-0.9); ap.add_argument("--amin", type=float, default=0.5); ap.add_argument("--amax", type=float, default=400)
ap.add_argument("--share", type=float, default=0.6); a = ap.parse_args()
t0 = time.time(); z = np.load(a.pred); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
P = Part(V, F, L); kf, ke, E = CL.curvature(P, 0.12); fa, fb = E["fa"], E["fb"]
m = ke > a.groove
n, c = connected_components(coo_matrix((np.ones(m.sum()), (fa[m], fb[m])), shape=(len(F),) * 2), directed=False)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
K = int(L.max()) + 1; S = np.zeros((n, K)); np.add.at(S, (c, L), ar); A = S.sum(1)
win = S.argmax(1); sh = S.max(1) / np.maximum(A, 1e-12)
ok = (A >= a.amin) & (A <= a.amax) & (sh >= a.share)
L2 = np.where(ok[c], win[c], L); ch = L2 != L
print(f"{n} pieces, {ok.sum()} voted; changed {ar[ch].sum():.1f} mm2 ({ch.sum()} faces)  {time.time()-t0:.0f} s")
out = {k: z[k] for k in z.files}; out["l"] = L2.astype(z["l"].dtype); np.savez(a.out, **out)
