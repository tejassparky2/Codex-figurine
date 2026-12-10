"""A2 probe: fist intervals along the staff axis, body direction, flat side vs crescent normal and ribbon strips."""
import json, numpy as np
z = np.load("strong_a1.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; K = z["kind"]
G = json.load(open("staff_geo.json")); m = np.array(G["m"]); d = np.array(G["d"]); nrm = np.array(G["nrm"])
c = V[F].mean(1); w = c - m; t = w @ d; pv = w - np.outer(t, d); r = np.linalg.norm(pv, axis=1)
print("labels", np.bincount(L.astype(int)), "kind", np.bincount(K))
a = nrm - (nrm @ d) * d; a /= np.linalg.norm(a); b = np.cross(d, a)
ang = np.degrees(np.arctan2(pv @ b, pv @ a))
for t0 in np.arange(-56, 60, 2.0):
    s = (t >= t0) & (t < t0 + 2)
    out = []
    for rr in (3.0, 4.0, 6.0):
        q = s & (r < rr)
        out.append("r<%g: %s" % (rr, np.bincount(L[q].astype(int), minlength=6)))
    print(f"t {t0:5.0f}", " | ".join(out))
# body direction: figure centroid (non staff faces) projected perp to axis at the fists
fig = (K == 0) & ~np.isin(L, [3, 5])
cen = c[fig].mean(0); wc = cen - m; pc = wc - (wc @ d) * d
print("body dir (perp)", (pc / np.linalg.norm(pc)).round(3), "|", np.linalg.norm(pc).round(1), "mm; +nrm.body", round(float(a @ pc / np.linalg.norm(pc)), 3))
print("frame a(+nrm)", a.round(3), "b", b.round(3))
for k in (4,):
    q = K == k
    print("ribbon strips: angle from +nrm", np.percentile(ang[q], [2, 25, 50, 75, 98]).round(0), "t", t[q].min().round(1), t[q].max().round(1))
    qq = q & (ang > 0); print("  ang>0", np.percentile(ang[qq], [2, 50, 98]).round(0) if qq.any() else None)
    qq = q & (ang < 0); print("  ang<0", np.percentile(ang[qq], [2, 50, 98]).round(0) if qq.any() else None)
