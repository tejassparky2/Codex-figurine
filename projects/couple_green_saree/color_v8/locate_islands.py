"""color_v8 helper: skin islands enclosed (>95 % of their border) by white on one head: area + head-frame (u, v, n).
usage: locate_islands.py in.npz who"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, v8, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = np.load(sys.argv[1]); who = sys.argv[2]; pid = 0 if who == "groom" else 1
V0 = z["v"].astype(float); F0 = z["f"].astype(np.int64); L0 = z["l"].astype(int); per = z["person"].astype(int)
o, R, U, N, D = v8.frame(who)
c0 = V0[F0].mean(1); RAD = float(sys.argv[3]) if len(sys.argv) > 3 else 1.6 * D
m = (per == pid) & (np.linalg.norm(c0 - o, axis=1) < RAD)
idx = np.flatnonzero(m); rm = -np.ones(len(V0), np.int64); vs = np.unique(F0[m]); rm[vs] = np.arange(len(vs))
V, F, L = V0[vs], rm[F0[m]], L0[m]
fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
_, ar = meshops.face_normals_areas(V, F)
sk = L == v8.SKIN; e = sk[fa] & sk[fb]
nc, cp = connected_components(coo_matrix((np.ones(e.sum()), (fa[e], fb[e])), shape=(len(F),) * 2), directed=False)
nbw = np.zeros(nc); nba = np.zeros(nc); dd = sk[fa] != sk[fb]
for x, y in ((fa[dd], fb[dd]), (fb[dd], fa[dd])):
    k = sk[x]; np.add.at(nba, cp[x[k]], EL[dd][k]); np.add.at(nbw, cp[x[k]], EL[dd][k] * (L[y[k]] == v8.WHITE))
enc = np.flatnonzero((nba > 0) & (nbw / np.maximum(nba, 1e-9) > 0.95))
c = V[F].mean(1)
for k in enc:
    s = (cp == k) & sk; p = c[s].mean(0) - o
    print(f"island {k}: {ar[s].sum():.4f} mm2, {s.sum()} faces, u {p @ R:+.2f} v {p @ U:+.2f} n {p @ N:+.2f}, global faces {idx[np.flatnonzero(s)][:3]}")
