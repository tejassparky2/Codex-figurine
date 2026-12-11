"""Kylo s1: per-face labels 0 coat 1 black 2 white by alpha-expansion graph cut on the Tripo texture (Lab distance to
prototypes measured on THIS texture, k-means) with crease-cheap pairwise costs (edges settle in the fur creases).
Rules: black only on the head front (nose, mouth, eyes); white only on the front (muzzle, chest, eyes).
Islands < 1.0 mm2 merged. out: work/lab_s1.npy, work/adj.npz"""
import sys, time, numpy as np
R = r"C:/Users/tejas/Documents/figurines/scripts"; sys.path.insert(0, R)
import meshops
from crease_snap import alpha_expansion, crease_weights, merge_islands
t0 = time.time()
z = np.load("intake/mesh.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); n = len(F)
FL = np.load("work/face_lab.npy").astype(float)
nrm, area = meshops.face_normals_areas(V, F); C = V[F].mean(1)
ei, ej, ev = meshops.face_adjacency(F, len(V))
elen = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ang = np.degrees(np.arccos(np.clip((nrm[ei] * nrm[ej]).sum(1), -1, 1)))
convex = ((C[ej] - C[ei]) * nrm[ei]).sum(1) < 0
np.savez("work/adj.npz", ei=ei, ej=ej, elen=elen, ang=ang, convex=convex)
PROTO = {0: [(32, 37, 42), (40, 40, 48), (44, 41, 52), (48, 41, 55), (54, 38, 55), (26, 30, 34)],
         1: [(8, 4, 6), (11, 7, 9), (16, 9, 12), (22, 12, 16)],
         2: [(70, 16, 40), (76, 12, 32), (64, 22, 44), (84, 6, 20), (92, 2, 8)]}
LUMA = 0.5; feat = FL.copy(); feat[:, 0] *= LUMA
U = np.zeros((n, 3))
for k, pts in PROTO.items():
    P = np.array(pts, float); P[:, 0] *= LUMA
    U[:, k] = np.min(np.linalg.norm(feat[:, None] - P[None], axis=2), 1)
U *= area[:, None] ** 0.5 * 0 + 1
allowed = np.ones((n, 3), bool)
allowed[~((C[:, 2] > 70) & (C[:, 1] < -15)), 1] = False
allowed[C[:, 1] > 5, 2] = False
U[~allowed] = 1e4
w = 2.0 * elen * crease_weights(ang, convex)
init = U.argmin(1)
lab = alpha_expansion(U, ei, ej, w, init, iters=3)
lab = merge_islands(lab, ei, ej, elen, area, 1.0)
np.save("work/lab_s1.npy", lab.astype(np.int8))
for k, nm in enumerate(["coat", "black", "white"]): print(nm, round(float(area[lab == k].sum()), 1), "mm2")
print("%.0f s" % (time.time() - t0))
