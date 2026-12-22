"""probe: black / white connected components near the autocheck findings (working frame via r1e.load)"""
import sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "color_r1e"))
import r1e
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = r1e.load(sys.argv[1], "bride"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(int)
o, eu, ev, en, _ = r1e.frame("bride")
C = V[F].mean(1); q = C - o; a, b, h = q @ eu, q @ ev, q @ en
A = r1e.areas(V, F)
box = (np.abs(a) < 7.5) & (b > -2.0) & (b < 4.0) & (h > -5)
for lab in (1, 2):
    sel = np.flatnonzero(box & (L == lab))
    e = np.r_[F[sel][:, [0, 1]], F[sel][:, [1, 2]], F[sel][:, [2, 0]]]
    # face adjacency via shared vertex (edge) among selected
    key = np.minimum(e[:, 0], e[:, 1]) * len(V) + np.maximum(e[:, 0], e[:, 1])
    fi = np.tile(np.arange(len(sel)), 3)
    o_ = np.argsort(key); ks = key[o_]; same = ks[1:] == ks[:-1]
    fa, fb = fi[o_][:-1][same], fi[o_][1:][same]
    n, cc = connected_components(coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(sel), len(sel))), directed=False)
    ar = np.bincount(cc, A[sel], n)
    print("label", lab, "components", n)
    for k in np.argsort(-ar)[:25]:
        m = cc == k
        print(f"  area {ar[k]:.3f}  a {a[sel][m].mean():+.2f}  b {b[sel][m].mean():+.2f}  h {h[sel][m].mean():+.2f}  faces {m.sum()}")
