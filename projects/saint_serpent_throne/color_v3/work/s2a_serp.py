"""v3 s2a: serpent | saint surface seeds by a 2-label min-cut on the surface (NEW for v3: the r1 colour-component rule
put the neck stripes and the hood-top crescents on the SAINT, because they touch the robe drape at his left shoulder and
join the robe's orange component). Unary: black components >= 20 mm2 -> serpent (pupils < 20 mm2 stay saint),
skin / red / brown -> saint (strong); orange / white free (0). Pairwise lam * edge length * crease weight (concave
creases cheap: the robe|neck junction is a concave crease), so the free stripes go with the side they share the
longest smooth border with. out: serp_seed.npy (bool per raw face), s2a.json"""
import sys, json, time
import numpy as np, maxflow
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path[:0] = ["../../../../scripts"]
import meshops, pal
t0 = time.time()
z = np.load("raw.npz"); V, F = z["v"].astype(float), z["f"].astype(np.int64); L = np.load("lab_seed.npy").astype(int)
n = len(F); c = V[F].mean(1); nrm, A = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
blk = L == pal.BLACK
s = blk[fa] & blk[fb]
nc, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(n, n)), directed=False)
ca = np.bincount(cp, weights=A, minlength=nc)
big = blk & (ca[cp] >= 20.0)
ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
convex = np.einsum("ij,ij->i", c[fb] - c[fa], nrm[fa]) < 0
LAM = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
w = LAM * EL * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))
BIG = 1e3
# v3 c: skin / red specks inside the neck stripes (dark shading) pulled the stripes to the saint in run b ->
# strong saint only for skin/red/brown components >= 20 mm2, and black < 20 mm2 only in the eye box (pupils)
sr_m = np.isin(L, [pal.SKIN, pal.RED, pal.BROWN])
s2_ = (L[fa] == L[fb]) & sr_m[fa]
nc2, cp2 = connected_components(coo_matrix((np.ones(s2_.sum()), (fa[s2_], fb[s2_])), shape=(n, n)), directed=False)
ca2 = np.bincount(cp2, weights=A, minlength=nc2)
srbig = sr_m & (ca2[cp2] >= 20.0)
eyeb = (np.abs(c[:, 0]) < 12) & (c[:, 2] > 110) & (c[:, 2] < 126) & (c[:, 1] < -4)
cost_serp = np.where(srbig | (L == pal.GOLD) | (blk & ~big & eyeb), BIG * A, 0.0)   # cost of labelling serpent
cost_saint = np.where(big, BIG * A, 0.0)                                                                # cost of labelling saint
# v3 b: free orange / white faces enclosed by concave creases (the raised neck stripes) flipped to the saint in run a;
# weak prior by distance: nearer the serpent black than the saint skin/red by > 2 mm -> serpent, the reverse -> saint
from scipy.spatial import cKDTree
PRI = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
sr = srbig
d_b = cKDTree(c[big]).query(c, workers=-1)[0]; d_s = cKDTree(c[sr]).query(c, workers=-1)[0]
free = np.isin(L, [pal.ORANGE, pal.WHITE])
zone = (c[:, 2] > 122) | ((c[:, 2] > 75) & (nrm[:, 1] < -0.4)) | ((c[:, 2] > 95) & (np.abs(c[:, 0]) > 31)) | ((c[:, 2] > 105) & (np.abs(c[:, 0]) > 16))   # v3 f: + outer hood rims / crescent sides   # v3 d: run c pulled the robe at his sides/back (z 30-105) -> prior only on the hood tops and the front-facing necks
cost_saint = cost_saint + np.where(free & zone & (d_b < d_s - 2.0) & (d_s > 6.0), PRI * A, 0.0)
cost_serp = cost_serp + np.where(free & ((d_s < d_b - 2.0) | ~zone), PRI * A, 0.0)   # v3 e: robe strips at his back sides (free, enclosed by creases) -> saint
# pot zone and the seat below the slab top stay saint/pot (never serpent)
cost_serp = np.where(c[:, 2] < 9.0, BIG * A, cost_serp)
g = maxflow.Graph[float](n, len(fa)); g.add_nodes(n)
g.add_edges(fa, fb, w, w)
g.add_grid_tedges(np.arange(n), cost_serp, cost_saint)   # source side = saint (pays cost_serp if cut to sink=serpent)
g.maxflow()
serp = g.get_grid_segments(np.arange(n))                  # True = sink side = serpent
rep = {"lam": LAM, "serpent_mm2": round(float(A[serp].sum()), 1), "black_big_mm2": round(float(A[big].sum()), 1),
       "orange_white_to_serpent_mm2": round(float(A[serp & np.isin(L, [pal.ORANGE, pal.WHITE])].sum()), 1),
       "black_on_saint_mm2": round(float(A[~serp & blk].sum()), 2), "sec": round(time.time() - t0, 1)}
print(rep); json.dump(rep, open("s2a.json", "w"), indent=1)
np.save("serp_seed.npy", serp)
