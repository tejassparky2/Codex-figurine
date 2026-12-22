"""r5f_eyespecks.py IN OUT : in boxes round both eyes, small single-colour islands (white specks outside the almond, skin specks
between the lash teeth) take the colour that surrounds them (the speck step of colour_cleanup, eye boxes only). Shape unchanged."""
import sys, numpy as np, scipy.sparse as sp, scipy.sparse.csgraph as cg
d = dict(np.load(sys.argv[1])); V, F, L = d["v"], d["f"], d["l"].copy()
C = V[F].mean(1); A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
W = np.where(L == 2)[0]
eye = W[(C[W, 2] > 115) & (C[W, 2] < 128) & (C[W, 1] < -30) & (C[W, 0] > -50) & (C[W, 0] < -10)]
cx = C[eye]; k = cx[:, 0] < np.median(cx[:, 0]); cents = [cx[k].mean(0), cx[~k].mean(0)]
print("eye centres", [np.round(c, 2).tolist() for c in cents])
box = np.zeros(len(F), bool)
for c in cents: box |= (np.abs(C - c) < [5.5, 4, 3.5]).all(1)
# face adjacency through shared edges
e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1)
fid = np.repeat(np.arange(len(F)), 3); key = e[:, 0].astype(np.int64) * len(V) + e[:, 1]
o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
a, b = fid[o][:-1][same], fid[o][1:][same]
changed = 0
for it in range(3):
    m = box[a] & box[b] & (L[a] == L[b])
    G = sp.coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(F), len(F)))
    n, comp = cg.connected_components(G, directed=False)
    inb = np.where(box)[0]; ar = np.bincount(comp[inb], A[inb], n)
    for lab, lim in ((2, 0.35), (0, 0.35), (1, 0.12)):     # white specks, skin specks, tiny black specks
        small = np.unique(comp[inb][(L[inb] == lab) & (ar[comp[inb]] < lim)])
        for cid in small:
            fs = np.where(comp == cid)[0]; fs = fs[box[fs]]
            s = set(fs.tolist()); nb = np.concatenate([b[np.isin(a, fs)], a[np.isin(b, fs)]]); nb = nb[~np.isin(nb, fs)]
            if len(nb) == 0: continue
            lab_n = np.bincount(L[nb], minlength=8); new = lab_n.argmax()
            if new != lab: L[fs] = new; changed += A[fs].sum()
print("speck area changed %.3f mm2" % changed)
d["l"] = L; np.savez_compressed(sys.argv[2], **d)
