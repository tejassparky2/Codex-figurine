"""s7: fixes for the saint autocheck findings that print (>= 0.5 mm2, outer surface): (1) skin below z 45 (shadow at the
cushion foot, no skin there in the art) -> neighbour label; (2) islands < 3 mm2 of skin/orange/red whose border is
>= 80 % one other of skin/orange/red -> that label (orange specks on the raised hand and belly), face box excluded;
(3) REVERTED: brown -> hem colour under the hem tips at the base cut painted an orange line along the plinth front
(the sliver is 0.2 mm tall, below one 0.16 mm layer pair: left as is, print-resolution bar); (4) the orange cap on the
raised hand's thumb tip (texture bleed from the robe, 17.8 mm2 component at x -8.9 y -13.7 z 83.4; the clay is one
finger) -> skin. in clean_saint.npz -> fix_saint.npz"""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path[:0] = ["../../../../scripts"]; import meshops, pal
z = np.load("clean_saint.npz"); V, F, L = z["v"], z["f"].astype(np.int64), z["l"].astype(int).copy()
cap = np.load("lab_saint.npz")["cap"]
n = len(F); c = V[F].mean(1); A = meshops.face_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
L0 = L.copy()
def nbr_major(mask, allowed):
    M = np.zeros((n, 7))
    for x, y in ((fa, fb), (fb, fa)):
        k = mask[x] & ~mask[y]; np.add.at(M, (x[k], L[y][k]), EL[k])
    M[:, [i for i in range(7) if i not in allowed]] = 0
    return M
for _ in range(40):                                   # (1) + (3) grow neighbour labels into the bad faces
    b1 = (L == pal.SKIN) & (c[:, 2] < 45) & ~cap
    b3 = np.zeros(n, bool)
    done = 0
    for bad, allowed in ((b1, (pal.ORANGE, pal.RED, pal.BROWN)), (b3, (pal.ORANGE, pal.RED))):
        if not bad.any(): continue
        M = nbr_major(bad, allowed); ok = bad & (M.sum(1) > 0)
        L[ok] = M[ok].argmax(1); done += int(ok.sum())
    if not done: break
face = (np.abs(c[:, 0]) < 16) & (c[:, 2] > 95) & (c[:, 1] < 6)
for _ in range(3):                                    # (2) small enclosed islands among skin / orange / red
    same = L[fa] == L[fb]
    nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
    ca = np.bincount(comp, weights=A, minlength=nc)
    d = ~same; rows = np.r_[comp[fa[d]], comp[fb[d]]]; nb = np.r_[L[fb[d]], L[fa[d]]]; ln = np.r_[EL[d], EL[d]]
    B = coo_matrix((ln, (rows, nb)), shape=(nc, 7)).toarray()
    frac = B.max(1) / np.maximum(B.sum(1), 1e-9); tgt = B.argmax(1)
    lab_c = np.zeros(nc, int); lab_c[comp] = L
    sel = (ca < 3.0) & (frac >= 0.8) & np.isin(lab_c, [pal.SKIN, pal.ORANGE, pal.RED]) & np.isin(tgt, [pal.SKIN, pal.ORANGE, pal.RED])
    ch = sel[comp] & ~face & ~cap
    if not ch.any(): break
    L[ch] = tgt[comp][ch]
same = L[fa] == L[fb]                                 # (4) thumb tip
nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
d = np.linalg.norm(c - np.array([-8.9, -13.7, 83.4]), axis=1)
for k in np.unique(comp[(d < 2.5) & (L == pal.ORANGE)]):
    m = comp == k
    if A[m].sum() < 30: L[m] = pal.SKIN; print("thumb orange -> skin", round(float(A[m].sum()), 2), "mm2")
chg = L != L0
print("changed", round(float(A[chg].sum()), 2), "mm2 /", int(chg.sum()), "faces;", {pal.NAMES[k]: round(float(A[(L0 == k) & chg].sum()), 2) for k in range(7) if ((L0 == k) & chg).any()}, "->",
      {pal.NAMES[k]: round(float(A[(L == k) & chg].sum()), 2) for k in range(7) if ((L == k) & chg).any()})
np.savez("fix_saint.npz", v=V, f=F.astype(np.int32), l=L.astype(np.int8), cap=cap)   # v3: cap kept for the face steps
