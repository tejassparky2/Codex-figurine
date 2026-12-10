"""A17 probe 2: neck profile per angle (t 40-60) and the hand top around the collar per angle."""
import json, numpy as np
G = json.load(open("a2c_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
z = np.load("staff_a5.npz"); V = z["v"].astype(float) - m; F = z["f"]; L = z["l"]; K = z["kind"]
t = V @ d; r = np.hypot(V @ U, V @ B); a = np.degrees(np.arctan2(V @ B, V @ U))
print("rmax per t (rows) x angle sector 45deg (cols -180..135)")
for t0 in np.arange(40, 62, 1.0):
    row = []
    for a0 in range(-180, 180, 45):
        s = (t >= t0) & (t < t0 + 1) & (a >= a0) & (a < a0 + 45)
        row.append("%5.2f" % (r[s].max() if s.any() else 0))
    vl = np.zeros(len(V), int) - 1; 
    print("t %4.1f " % t0, " ".join(row))
fz = np.load("figure_a16d.npz"); FV = fz["v"].astype(float) - m; FF = fz["f"]; FL = fz["l"]
c = FV[FF].mean(1); ft = c @ d; fr = np.hypot(c @ U, c @ B); fa = np.degrees(np.arctan2(c @ B, c @ U))
for a0 in range(-180, 180, 15):
    s = (FL == 0) & (fr > 4.05) & (fr < 8) & (ft > 15) & (ft < 40) & (fa >= a0) & (fa < a0 + 15)
    s2 = (fr > 4.05) & (fr < 6) & (ft > 15) & (ft < 45) & (fa >= a0) & (fa < a0 + 15)
    print("hand a %4d..%4d: skin top t %.2f (r %.1f); any label top r<6 %.2f labels %s" % (a0, a0 + 15, ft[s].max() if s.any() else -1, fr[s][ft[s].argmax()] if s.any() else -1,
          ft[s2].max() if s2.any() else -1, np.unique(FL[s2 & (ft > 26)]).tolist()))
