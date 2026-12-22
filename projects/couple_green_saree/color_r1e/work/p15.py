import sys, numpy as np
sys.path.insert(0, 'color_r1e'); import r1e
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = r1e.load(sys.argv[1], "bride"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"]; src = z["src"]; cap = z["cap"]
A = r1e.areas(V, F); o, eu, ev, en, _ = r1e.frame("bride"); q = V[F].mean(1) - o
a, b, h = q @ eu, q @ ev, q @ en
m = src == -1
print("src -1 faces", m.sum(), "mm2", A[m].sum().round(2), "cap", cap.sum())
print(" a range", np.percentile(a[m], [0, 50, 100]).round(2), "b", np.percentile(b[m], [0, 50, 100]).round(2))
for k in np.unique(L[m]): print("  label", k, A[m & (L == k)].sum().round(3))
nose = (np.abs(a - 1.85) < 2.5) & (np.abs(b + 3.65) < 2.5) & (h > -4)
for k in np.unique(L[nose]): print(" nose-box label", k, "all", A[nose & (L == k)].sum().round(3), "nath", A[nose & m & (L == k)].sum().round(3), "non-nath", A[nose & ~m & (L == k)].sum().round(3))
