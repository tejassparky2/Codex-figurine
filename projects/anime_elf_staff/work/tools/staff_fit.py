"""Fit the staff axis on raw150.npz: RANSAC line through red face centroids, then per-axial-bin profile."""
import sys, json, numpy as np
z = np.load(sys.argv[1]); v = z["v"].astype(np.float64); f = z["f"]; L = z["l"]
c = v[f].mean(1)
red = np.where(L == 5)[0]; P = c[red]; P = P[np.random.default_rng(1).choice(len(P), min(6000, len(P)), replace=False)]
rng = np.random.default_rng(0); best = (0, None)
for _ in range(1500):
    i, j = rng.choice(len(P), 2, replace=False); d = P[j] - P[i]; n = np.linalg.norm(d)
    if n < 40: continue
    d /= n; w = P - P[i]; r = np.linalg.norm(w - np.outer(w @ d, d), axis=1)
    k = (r < 2.0).sum()
    if k > best[0]: best = (k, (P[i], d))
p0, d = best[1]
w = P - p0; inl = np.linalg.norm(w - np.outer(w @ d, d), axis=1) < 2.0
Q = P[inl]; m = Q.mean(0); u, s, vt = np.linalg.svd(Q - m, full_matrices=False); d = vt[0]
if d[2] < 0: d = -d
t = (Q - m) @ d
print("inliers", inl.sum(), "of", len(P), "axis dir", d.round(4), "centre", m.round(2), "t range", t.min().round(1), t.max().round(1))
# profile of ALL faces near the axis
w = c - m; tt = w @ d; rr = np.linalg.norm(w - np.outer(tt, d), axis=1)
near = rr < 8
prof = []
for t0 in np.arange(np.floor(tt[near].min()), tt[near].max(), 2.0):
    s = near & (tt >= t0) & (tt < t0 + 2)
    if s.sum() == 0: continue
    for cl in (5, 3, 0):
        q = s & (L == cl) & (rr < 3.5)
        if q.sum() > 20:
            # radius = median distance; centre offset = mean perpendicular offset
            off = (w[q] - np.outer(tt[q], d)).mean(0)
            prof.append((round(float(t0), 1), int(cl), int(q.sum()), round(float(np.median(rr[q])), 2), round(float(np.linalg.norm(off)), 2)))
for p in prof: print(p)
json.dump({"centre": m.tolist(), "dir": d.tolist(), "t_red": [float(t.min()), float(t.max())]}, open(sys.argv[2], "w"), indent=1)
