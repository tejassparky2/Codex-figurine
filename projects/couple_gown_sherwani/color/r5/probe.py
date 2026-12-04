"""y (depth, front = small y) percentiles per label inside whole-frame boxes of a part npz.
usage: probe.py part.npz name X0 X1 Z0 Z1 [name X0 X1 Z0 Z1 ...]"""
import sys, numpy as np
S = 130 / 150; DZ = -0.8667
z = np.load(sys.argv[1]); v = (z["v"].astype(float) - [0, 0, DZ]) / S; c = v[z["f"]].mean(1); L = z["l"]
a = sys.argv[2:]
for i in range(0, len(a), 5):
    nm = a[i]; X0, X1, Z0, Z1 = map(float, a[i + 1:i + 5])
    m = (c[:, 0] > X0) & (c[:, 0] < X1) & (c[:, 2] > Z0) & (c[:, 2] < Z1)
    print(nm, {int(l): np.round(np.percentile(c[m & (L == l), 1], [2, 25, 50, 75, 98]), 2).tolist() for l in np.unique(L[m])})
