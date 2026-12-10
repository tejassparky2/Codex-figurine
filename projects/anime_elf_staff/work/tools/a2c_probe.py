"""A2c probe: raw150 Tripo rod vs the fitted axis (red faces radius per t), non-staff faces within r 3.0 outside the
fists, hand skin top near the axis (upper fist top per angle from the body side U), strong_a1 staff-top section."""
import json, numpy as np
G = json.load(open("a2b_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
z = np.load("raw150.npz"); V = z["v"].astype(float); F = z["f"]; L = z["l"]
print("raw labels", np.unique(L, return_counts=True), "kinds", np.unique(z["kind"]))
c = V[F].mean(1) - m; t = c @ d; x = c @ U; y = c @ B; r = np.hypot(x, y); ang = np.degrees(np.arctan2(y, x))
LF, UF = (-10.3, -0.3), (13.7, 28.3)
red = (L == 5) & (r < 4.5)
for a in np.arange(-56, 40, 4.0):
    s = red & (t > a) & (t < a + 4)
    sk = (L == 0) & (r < 4.0) & (t > a) & (t < a + 4)
    oth = (~np.isin(L, (0, 5))) & (r < 3.0) & (t > a) & (t < a + 4)
    if s.sum() or sk.sum() or oth.sum():
        cx, cy = (x[s].mean(), y[s].mean()) if s.any() else (0, 0)
        print("t %5.1f..%5.1f red n %5d r max %.2f r med %.2f centre off (%.2f,%.2f) | skin r<4: %5d | other labels r<3.0: %d %s" % (
            a, a + 4, s.sum(), r[s].max() if s.any() else 0, np.median(r[s]) if s.any() else 0, cx, cy, sk.sum(), oth.sum(), np.unique(L[oth]).tolist()))
# upper fist top: per 30 deg sector (0 = body side U), max t of skin faces at r 2.15..4.5 near the upper fist top
for nm, (lo, hi) in (("upper", (24.0, 32.0)), ("lower-top", (-4.0, 3.0)), ("lower-bottom", (-14.0, -6.0))):
    s = (L == 0) & (r > 2.0) & (r < 4.5) & (t > lo) & (t < hi)
    out = []
    for a0 in range(-180, 180, 30):
        q = s & (ang >= a0) & (ang < a0 + 30)
        out.append("%d:%s" % (a0 + 15, ("%.1f" % t[q].max()) if q.any() else "-"))
    print(nm, "skin max t per sector (r 2.0..4.5):", " ".join(out))
    if nm.startswith("lower-bottom"):
        out = []
        for a0 in range(-180, 180, 30):
            q = s & (ang >= a0) & (ang < a0 + 30); out.append("%d:%s" % (a0 + 15, ("%.1f" % t[q].min()) if q.any() else "-"))
        print(nm, "skin MIN t per sector:", " ".join(out))
# strong_a1 top section near t 27..33: per t, max r per 30 deg sector for faces with t in [a, a+0.5]
z2 = np.load("strong_a1.npz"); V2 = z2["v"].astype(float); F2 = z2["f"]; L2 = z2["l"]; K2 = z2["kind"]
c2 = V2[F2].mean(1) - m; t2 = c2 @ d; x2 = c2 @ U; y2 = c2 @ B; r2 = np.hypot(x2, y2); a2 = np.degrees(np.arctan2(y2, x2))
st = (~np.isin(L2, (0,))) & (r2 < 9)
for a in np.arange(27.0, 34.0, 0.5):
    q = st & (t2 > a) & (t2 < a + 0.5) & ((K2 > 0) | (L2 == 5))
    out = []
    for a0 in range(-180, 180, 45):
        qq = q & (a2 >= a0) & (a2 < a0 + 45); out.append("%.1f" % r2[qq].max() if qq.any() else "-")
    print("strong_a1 staff t %.1f: n %d labels %s, max r per 45 deg sector (from -180): %s" % (a, q.sum(), np.unique(L2[q]).tolist(), " ".join(out)))
