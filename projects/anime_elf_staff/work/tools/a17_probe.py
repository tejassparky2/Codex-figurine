"""A17 probe: staff_a5 parts by kind / label along the axis (t) and radius."""
import json, numpy as np
G = json.load(open("a2c_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
z = np.load("staff_a5.npz"); V = z["v"].astype(float); F = z["f"]; L = z["l"]; K = z["kind"]
c = V[F].mean(1) - m; t = c @ d; x = c @ U; y = c @ B; r = np.hypot(x, y); a = np.degrees(np.arctan2(y, x))
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
print("faces", len(F), "keys", z.files)
for k in np.unique(K):
    for l in np.unique(L[K == k]):
        s = (K == k) & (L == l)
        print("kind %d l %d: n %d area %.1f t %.1f..%.1f r %.2f..%.2f" % (k, l, s.sum(), ar[s].sum(), t[s].min(), t[s].max(), r[s].min(), r[s].max()))
for t0 in range(-56, 100, 2):
    s = (t >= t0) & (t < t0 + 2)
    if not s.any(): continue
    print("t %4d: rmax %.2f  r95 %.2f  kinds %s labels %s  rmax-angle %.0f" % (t0, r[s].max(), np.percentile(r[s], 95), np.unique(K[s]).tolist(), np.unique(L[s]).tolist(), a[s][r[s].argmax()]))
pv = V - m; tv = pv @ d
print("staff t range %.2f..%.2f" % (tv.min(), tv.max()))
# figure fist top per 10 deg near the socket
fz = np.load("figure_a16d.npz"); FV = fz["v"].astype(float) - m; ft = FV @ d; fx = FV @ U; fy = FV @ B; fr = np.hypot(fx, fy); fa = np.degrees(np.arctan2(fy, fx))
for a0 in range(-180, 180, 15):
    s = (fr > 2.2) & (fr < 4.6) & (ft > 20) & (ft < 34) & (np.abs(((fa - a0 - 7.5) + 180) % 360 - 180) < 7.5)
    print("fist a %4d: top t %.2f  (r 2.2-4.6)" % (a0 + 7, ft[s].max() if s.any() else -1))
