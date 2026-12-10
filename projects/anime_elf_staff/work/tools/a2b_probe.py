"""A2b probe: body direction around the staff axis + hand angular coverage per fist (strong_a1 skin faces)."""
import json, numpy as np
G = json.load(open("a2_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
z = np.load("strong_a1.npz"); V = z["v"].astype(float); F = z["f"]; L = z["l"]; K = z["kind"]
c = V[F].mean(1); P = c - m; t = P @ d; x = P @ U; y = P @ B; r = np.hypot(x, y); ang = np.degrees(np.arctan2(y, x))
# body: all faces with t in -40..40 and r > 8 (torso), mean direction
sel = (np.abs(t) < 30) & (r > 6)
bx, by = x[sel].mean(), y[sel].mean(); print("body dir angle from U: %.1f deg (r %.1f)" % (np.degrees(np.arctan2(by, bx)), np.hypot(bx, by)))
# front of figure = -Y world; angle of -Y in the frame
fy = np.array([0, -1.0, 0]); print("front(-Y) angle from U: %.1f deg" % np.degrees(np.arctan2(fy @ B, fy @ U)))
print("labels present", np.unique(L, return_counts=True))
for nm, (a, b) in (("lower", (-10.3, -0.3)), ("upper", (13.7, 28.3))):
    s = (t > a) & (t < b) & (r > 2.0) & (r < 6) & (L == 0)
    h, _ = np.histogram(ang[s], bins=36, range=(-180, 180))
    print(nm, "skin faces near axis", s.sum(), "coverage bins (10 deg, from -180):")
    print("  ", "".join("#" if v > 20 else ("+" if v > 0 else ".") for v in h))
    for rr in (3.0, 3.5, 4.0):
        s2 = (t > a) & (t < b) & (r > 2.3) & (r < rr) & (L == 0); h2, _ = np.histogram(ang[s2], bins=36, range=(-180, 180))
        print("   r<%.1f" % rr, "".join("#" if v > 20 else ("+" if v > 0 else ".") for v in h2))
    s5 = (t > a - 2) & (t < b + 2) & (r < 3.2) & (L == 5)
    print("  red faces within r 3.2:", s5.sum(), "kinds", np.unique(K[s5], return_counts=True))
