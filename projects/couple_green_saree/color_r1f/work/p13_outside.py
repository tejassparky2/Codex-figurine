"""check: label area per colour OUTSIDE her eye + brow boxes, r1e vs r1f (must be equal: nothing else touched)"""
import sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "color_r1e"))
import r1e
o, eu, ev, en, _ = r1e.frame("bride")
for p in sys.argv[1:]:
    z = r1e.load(p, "bride"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(int)
    C = V[F].mean(1); q = C - o; a, b, h = q @ eu, q @ ev, q @ en
    box = (np.abs(a) < 7.6) & (b > -2.0) & (b < 3.9) & (h > -5.0)
    A = r1e.areas(V, F)
    print(p, "outside", np.round(np.bincount(L[~box], A[~box], 6), 3).tolist(), "inside", np.round(np.bincount(L[box], A[box], 6), 3).tolist())
