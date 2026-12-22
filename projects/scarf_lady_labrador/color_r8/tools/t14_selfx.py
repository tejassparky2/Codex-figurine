"""t14_selfx.py REF.npz MESH.npz [R=0.25] : self-crossing check after a clay move (FACE_LESSONS 'no eyelid self-crossing').
Faces of MESH touched by a vertex that moved vs REF (same vertex count) + every face within R mm of them; triangle-triangle crossings
between a touched face and any non-adjacent candidate (Moller-Trumbore on the 3 edges of each against the other). Also counts sharp
folds (adjacent touched faces with normals at > 120 deg). Prints the counts and the crossing places (face-frame a, b)."""
import sys, os, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
A = np.load(sys.argv[1]); B = np.load(sys.argv[2]); V0 = A["v"]; V = B["v"]; F = B["f"].astype(np.int64); R = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25
assert len(V0) == len(V), "vertex counts differ"
mv = np.linalg.norm(V - V0, axis=1) > 1e-9; T = np.flatnonzero(mv[F].any(1)); C = V[F].mean(1)
tree = cKDTree(C); cand = np.unique(np.concatenate(tree.query_ball_point(C[T], R))); print("touched faces", len(T), "candidates", len(cand))
rf = np.linalg.norm(V[F] - C[:, None], axis=2).max(1)
tT = cKDTree(C[T]); tC = cKDTree(C[cand]); rr = 2 * np.percentile(rf[cand], 99.5)
pairs = tT.query_ball_tree(tC, rr); I = np.repeat(T, [len(p) for p in pairs]); J = cand[np.concatenate([np.asarray(p, int) for p in pairs])]
big = cand[rf[cand] > rr / 2]
if len(big):                                                     # big faces: pair them with everything near by their own radius
    pb = tree.query_ball_point(C[big], rf[big] + rf[cand].max()); I = np.r_[I, np.repeat(big, [len(p) for p in pb])]; J = np.r_[J, np.concatenate([np.asarray(p, int) for p in pb])]
k = I != J; I, J = I[k], J[k]; k = np.linalg.norm(C[I] - C[J], axis=1) < rf[I] + rf[J]; I, J = I[k], J[k]
sh = (F[I][:, :, None] == F[J][:, None, :]).any((1, 2)); I, J = I[~sh], J[~sh]
pr = np.unique(np.sort(np.c_[I, J], 1), axis=0); I, J = pr[:, 0], pr[:, 1]; print("pairs tested", len(I))
def seg_hits(P0, P1, Ta):                                       # segment P0-P1 vs triangles Ta (n,3,3): strict interior crossing
    d = P1 - P0; e1 = Ta[:, 1] - Ta[:, 0]; e2 = Ta[:, 2] - Ta[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-14
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = P0 - Ta[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (d * q).sum(1) * inv; t = (e2 * q).sum(1) * inv
    eps = 1e-7; return ok & (u > eps) & (v > eps) & (u + v < 1 - eps) & (t > eps) & (t < 1 - eps)
hit = np.zeros(len(I), bool)
for s0 in range(0, len(I), 400000):
    i, j = I[s0:s0 + 400000], J[s0:s0 + 400000]; TA, TB = V[F[i]], V[F[j]]; h = np.zeros(len(i), bool)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        h |= seg_hits(TA[:, a], TA[:, b], TB) | seg_hits(TB[:, a], TB[:, b], TA)
    hit[s0:s0 + 400000] = h
o, eu, ev, en = fgrid.frame(); X = C[I[hit]] - o
print("CROSSING face pairs:", int(hit.sum()))
if os.environ.get("XOUT"): np.save(os.environ["XOUT"], np.unique(np.r_[I[hit], J[hit]]))
if hit.any(): print("  at (a, b, h):", np.unique(np.round(np.c_[X @ eu, X @ ev], 0), axis=0).tolist())
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
n0 = np.cross(V0[F[:, 1]] - V0[F[:, 0]], V0[F[:, 2]] - V0[F[:, 0]]); n0 /= np.maximum(np.linalg.norm(n0, axis=1, keepdims=True), 1e-30)
e = np.sort(np.r_[F[T][:, [0, 1]], F[T][:, [1, 2]], F[T][:, [2, 0]]], 1); fe = np.r_[T, T, T]; o_ = np.lexsort(e.T[::-1]); e, fe = e[o_], fe[o_]
same = (e[1:] == e[:-1]).all(1); a_, b_ = fe[:-1][same], fe[1:][same]
print("sharp folds (>120 deg) among touched faces: before", int(((n0[a_] * n0[b_]).sum(1) < -0.5).sum()), "after", int(((n[a_] * n[b_]).sum(1) < -0.5).sum()))
