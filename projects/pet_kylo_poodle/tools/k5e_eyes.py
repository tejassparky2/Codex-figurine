"""Kylo: smooth the black edges of the Pixar eyes (same idea as k5 nose/mouth): black vertex indicator in a 7.5 mm
zone round each eye, Laplacian-smoothed ITER passes, conforming cut at 0.5; faces that leave black take the most
common non-black neighbour colour (white on the eyeball, coat on the lid).  usage: k5e_eyes.py in.npz out.npz [ITER]"""
import sys, json, numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/scripts"); sys.path.insert(0, r"C:/Users/tejas/Documents/figurines")
import meshops
from pipeline import conforming_cut as CC
from scipy.sparse import coo_matrix, diags
src, dst = sys.argv[1], sys.argv[2]; ITER = int(sys.argv[3]) if len(sys.argv) > 3 else 20
z = np.load(src); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); P = z["parent"]
E = json.load(open("work/eyes.json")); C = V[F].mean(1)
zone = np.zeros(len(F), bool)
for e in E.values(): zone |= np.linalg.norm(C - np.array(e["iris_c"]), axis=1) < 7.5
zv = np.zeros(len(V), bool); zv[F[zone].ravel()] = True
cnt = np.bincount(F.ravel(), minlength=len(V)).astype(float)
blk = np.bincount(F.ravel(), weights=np.repeat(L == 1, 3).astype(float), minlength=len(V)) / np.maximum(cnt, 1)
e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; e = e[zv[e[:, 0]] & zv[e[:, 1]]]
A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(V), len(V))).tocsr()
A.data[:] = 1; deg = np.asarray(A.sum(1)).ravel(); W = diags(1 / np.maximum(deg, 1)) @ A
s = blk.copy()
for _ in range(ITER):
    s2 = W @ s; s = np.where(zv & (deg > 0), 0.5 * s + 0.5 * s2, s)
field = np.where(zv, s - 0.5, np.nan)
V2, F2, arrs, ncut = CC.split(V, F, field, [L, P, zone.astype(np.int8)])
L2, P2, Z2 = arrs; Z2 = Z2.astype(bool)
fv = np.r_[field, np.zeros(len(V2) - len(field))]
fc = np.nanmean(fv[F2], 1); old = L2.copy()
# only black<->coat edges move (lash, lids): white faces never turn black, and black faces whose non-black
# neighbours are white (iris / catchlight circles) never turn white -> the designed circles stay exact
isb = Z2 & (fc > 0) & (old != 2); out = Z2 & (fc < 0) & (old == 1)
L2[isb] = 1; L2[out] = -1
ei, ej, _ = meshops.face_adjacency(F2, len(V2))
for it in range(60):
    u = np.where(L2 == -1)[0]
    if not len(u): break
    votes = np.zeros((len(F2), 3))
    for a, b in ((ei, ej), (ej, ei)):
        m = (L2[a] == -1) & (L2[b] >= 0) & (L2[b] != 1)
        np.add.at(votes, (a[m], L2[b[m]]), 1)
    has = votes[u].sum(1) > 0; win = votes[u].argmax(1)
    L2[u[has]] = np.where(win[has] == 2, 1, win[has])     # would become white -> stays black
L2[L2 == -1] = 0
print("cut", ncut, "into black", int((isb & (old != 1)).sum()), "out of black", int(out.sum()),
      "open edges", meshops.open_edge_count(F2, len(V2)))
np.savez(dst, v=V2.astype(np.float32), f=F2.astype(np.int32), l=L2.astype(np.int8), parent=P2.astype(np.int32))
