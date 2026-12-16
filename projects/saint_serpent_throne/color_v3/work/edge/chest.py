"""chest.py IN OUT : orange srichurnam line on the chest (customer 2026-12-16): raised 0.25 mm like the white marks, half as wide, from the top of the white mark down into the cloth."""
import sys, numpy as np, trimesh
sys.path[:0] = ["../../../..", "../../../../scripts"]
from pipeline import conforming_cut as CC
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
z = np.load(sys.argv[1]); V, F, L, cap = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int), z["cap"].astype(bool); X0, HW, TOP, R, UP = 0.25, 1.15, 95.0, 0.45, 0.25
def sd(P): x = np.abs(P[:, 0] - X0 - 0.012 * (P[:, 2] - 95)) - HW + R; w = P[:, 2] - TOP + R; return -(np.hypot(np.maximum(x, 0), np.maximum(w, 0)) + np.minimum(np.maximum(x, w), 0) - R)      # + inside
def zone(V, F, L): n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); c = V[F].mean(1); return (L == 0) & (n[:, 1] < 0) & (np.abs(c[:, 0] - X0) < 3) & (c[:, 2] > 76) & (c[:, 2] < 97) & (c[:, 1] < -3) & (c[:, 1] > -13.5)
for lv in (0.0, 0.10, 0.22):
    s = sd(V) - lv; ok = np.zeros(len(V), bool); ok[F[zone(V, F, L)]] = True; s[~ok | (np.abs(s) > 0.6)] = np.nan; V, F, (L, cap), n = CC.split(V, F, s, [L, cap]); print("cut", lv, n)
c = V[F].mean(1); m = zone(V, F, L) & (sd(c) > 0); a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); fi = np.tile(np.arange(len(F)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e = e[o]; fi = fi[o]; q = (e[1:] == e[:-1]).all(1); A, B = fi[:-1][q], fi[1:][q]; mm = m[A] & m[B]
_, cc = connected_components(coo_matrix((np.ones(mm.sum()), (A[mm], B[mm])), shape=(len(F),) * 2), directed=False); ids = np.unique(cc[m]); ar = [a[cc == k].sum() for k in ids]; print("pieces", sorted(np.round(ar, 2))[::-1][:5]); m = cc == ids[int(np.argmax(ar))]
L = L.copy(); L[m] = 1; vn = np.array(trimesh.Trimesh(V, F, process=False).vertex_normals); ins = np.zeros(len(V), bool); ins[F[m]] = True; bd = np.zeros(len(V), bool); bd[F[~m]] = True; t = np.clip(sd(V) / 0.22, 0, 1); near = np.zeros(len(V)); from scipy.spatial import cKDTree
rim = np.flatnonzero(ins & bd); t = np.minimum(t, np.clip(cKDTree(V[rim]).query(V)[0] / 0.22, 0, 1)); g = UP * t * t * (3 - 2 * t) * (ins & ~bd); d = vn[ins].mean(0); d /= np.linalg.norm(d); V = V + g[:, None] * d
np.savez(sys.argv[2], v=V, f=F, l=L, cap=cap); T = trimesh.Trimesh(V, F, process=False); print(sys.argv[2], "orange", a[m].sum().round(1), "mm2, z", V[F[m]][..., 2].min().round(1), V[F[m]][..., 2].max().round(1), "watertight", T.is_watertight, T.body_count)
