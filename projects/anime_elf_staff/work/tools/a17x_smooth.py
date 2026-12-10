"""A17x: smooth the traced moon outline (a17w_frame.json moon_poly, relative to O). Split at the two horn tips into the
OUTER edge and the INNER edge; each is a least-squares cubic B-spline with few interior knots (no wobble, curvature
changes slowly), both ends PINNED to the tips (heavy end weights + exact end snap). -> a17x_frame.json (+ plot)."""
import json, sys, numpy as np
from scipy import interpolate
F = json.load(open("a17w_frame.json")); P = np.array(F["moon_poly"]); tips = np.array(F["tips"])
NK_OUT, NK_IN = (int(a) for a in (sys.argv[1:3] if len(sys.argv) > 2 else (6, 4)))
iA = int(np.argmin(np.linalg.norm(P - tips[0], axis=1))); iB = int(np.argmin(np.linalg.norm(P - tips[1], axis=1)))
n = len(P); seg1 = P[np.r_[iA:iB + 1] % n] if iB > iA else P[np.r_[iA:iB + n + 1] % n]
seg2 = P[np.r_[iB:iA + n + 1] % n] if iA < iB else P[np.r_[iB:iA + 1] % n]
cen = P.mean(0); r1 = np.linalg.norm(seg1 - cen, axis=1).mean(); r2 = np.linalg.norm(seg2 - cen, axis=1).mean()
outer, inner = (seg1, seg2) if r1 > r2 else (seg2, seg1)
def fit(S, nk):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]; s /= s[-1]
    t = np.r_[[0] * 4, np.linspace(0, 1, nk + 2)[1:-1], [1] * 4]; w = np.ones(len(s)); w[[0, -1]] = 1e4
    sx = interpolate.make_lsq_spline(s, S[:, 0], t, k=3, w=w); sy = interpolate.make_lsq_spline(s, S[:, 1], t, k=3, w=w)
    L = s[-1]; q = np.linspace(0, 1, max(int(np.linalg.norm(np.diff(S, axis=0), axis=1).sum() / 0.2), 50))
    C = np.c_[sx(q), sy(q)]; C[0], C[-1] = S[0], S[-1]
    dev = np.max([np.min(np.linalg.norm(C - p, axis=1)) for p in S]); return C, dev
OC, dO = fit(outer, NK_OUT); IC, dI = fit(inner, NK_IN)
# closed polygon: outer from tip X to tip Y, then inner back from Y to X (drop duplicated tips)
if np.linalg.norm(OC[-1] - IC[0]) < np.linalg.norm(OC[-1] - IC[-1]): poly = np.r_[OC, IC[1:-1]]
else: poly = np.r_[OC, IC[::-1][1:-1]]
if np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]) < 0: poly = poly[::-1]
def curv(C):
    d1 = np.gradient(C, axis=0); d2 = np.gradient(d1, axis=0); return (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.linalg.norm(d1, axis=1) ** 3
sc = lambda C: int(np.sum(np.diff(np.sign(curv(C)[3:-3])) != 0))
print("outer knots %d max dev %.2f mm, curvature sign changes %d | inner knots %d max dev %.2f mm, sign changes %d | %d pts" % (NK_OUT, dO, sc(OC), NK_IN, dI, sc(IC), len(poly)))
F["moon_poly"] = poly.tolist(); F["_note"] = __doc__ + "\n" + F.get("_note", "")
json.dump(F, open("a17x_frame.json", "w"), indent=1)
from PIL import Image, ImageDraw
s = 20; img = Image.new("RGB", (40 * s, 40 * s), "white"); dr = ImageDraw.Draw(img); T = lambda p: (20 * s - p[0] * s, 22 * s - p[1] * s)
dr.polygon([T(p) for p in poly], outline=(0, 0, 0), fill=(240, 210, 120)); dr.line([T(p) for p in P] + [T(P[0])], fill=(255, 0, 0))
bx, by = F["ball2d"]; r = F["R_ORB"]; dr.ellipse([T((bx + r, by + r)), T((bx - r, by - r))], outline=(200, 0, 0), width=2)
img.save("renders/a17x_outline_smooth.png")
