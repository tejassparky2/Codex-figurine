"""A17y: as A17x, but outline points hidden behind the ball get weight 0.01 (the spline bridges them). A17x: smooth the traced moon outline (a17w_frame.json moon_poly, relative to O). Split at the two horn tips into the
OUTER edge and the INNER edge; each is a least-squares cubic B-spline with few interior knots (no wobble, curvature
changes slowly), both ends PINNED to the tips (heavy end weights + exact end snap). -> a17x_frame.json (+ plot)."""
import json, sys, numpy as np
from scipy import interpolate
F = json.load(open("a17y_frame_raw.json")); P = np.array(F["moon_poly"]); tips = np.array(F["tips"]); HID = np.array(F["hidden"])
NK_OUT, NK_IN = (int(a) for a in (sys.argv[1:3] if len(sys.argv) > 2 else (6, 4)))
iA = int(np.argmin(np.linalg.norm(P - tips[0], axis=1))); iB = int(np.argmin(np.linalg.norm(P - tips[1], axis=1)))
n = len(P); i1 = np.r_[iA:iB + 1] % n if iB > iA else np.r_[iA:iB + n + 1] % n
i2 = np.r_[iB:iA + n + 1] % n if iA < iB else np.r_[iB:iA + 1] % n
seg1, seg2 = P[i1], P[i2]; h1, h2 = HID[i1], HID[i2]
cen = P.mean(0); r1 = np.linalg.norm(seg1 - cen, axis=1).mean(); r2 = np.linalg.norm(seg2 - cen, axis=1).mean()
(outer, ho), (inner, hi_) = ((seg1, h1), (seg2, h2)) if r1 > r2 else ((seg2, h2), (seg1, h1))
def fit(S, nk, hid):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]; s /= s[-1]
    t = np.r_[[0] * 4, np.linspace(0, 1, nk + 2)[1:-1], [1] * 4]; w = np.where(hid, 0.01, 1.0); w[[0, -1]] = 1e4
    sx = interpolate.make_lsq_spline(s, S[:, 0], t, k=3, w=w); sy = interpolate.make_lsq_spline(s, S[:, 1], t, k=3, w=w)
    L = s[-1]; q = np.linspace(0, 1, max(int(np.linalg.norm(np.diff(S, axis=0), axis=1).sum() / 0.2), 50))
    C = np.c_[sx(q), sy(q)]; C[0], C[-1] = S[0], S[-1]
    dev = np.max([np.min(np.linalg.norm(C - p, axis=1)) for p in S[~hid]]); return C, dev
# A17y: the ball RESTS on the bottom of the inner arc (art: contact shadow): anchor point 0.9 mm inside the ball, straight down the stick
BC = np.array(F["ball2d"])
_dI = np.linalg.norm(inner - BC, axis=1); hi_ = hi_ | ((_dI < F['R_ORB'] + 1.6) & (inner[:, 1] < BC[1] - 0.5 * F['R_ORB']))   # A17y-2: lower ball zone = contact shadow, bridged smoothly
OV = float(__import__("os").environ.get("OV", "0.9")); AN = BC + np.array([0.0, -(F["R_ORB"] - OV)]); ka = int(np.argmin(np.linalg.norm(inner - AN, axis=1)))
RC = float(__import__("os").environ.get("RC", F["R_I"])); CC = AN + np.array([0.0, RC])     # A17y-2: lower ball zone -> the traced inner-circle radius through the contact point (art: ball rests at the bottom, gap opens like the art)
_z = hi_.copy(); inner = inner.copy(); inner[_z] = CC + (inner[_z] - CC) / np.linalg.norm(inner[_z] - CC, axis=1)[:, None] * RC; hi_ = hi_ & ~_z
print('lower-zone points put on the contact circle: %d (R %.2f)' % (_z.sum(), RC))
inner = np.r_[inner[:ka], [AN], inner[ka + 1:]]; hi_ = np.r_[hi_[:ka], [False], hi_[ka + 1:]].astype(bool)
_fit0 = fit
def fit(S, nk, hid, _a=None):
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]; s_ /= s_[-1]
    t = np.r_[[0] * 4, np.linspace(0, 1, nk + 2)[1:-1], [1] * 4]; w = np.where(hid, 0.01, 1.0); w[[0, -1]] = 1e4
    if _a is not None: w[_a] = 300.0
    from scipy import interpolate as I_
    sx = I_.make_lsq_spline(s_, S[:, 0], t, k=3, w=w); sy = I_.make_lsq_spline(s_, S[:, 1], t, k=3, w=w)
    q = np.linspace(0, 1, max(int(np.linalg.norm(np.diff(S, axis=0), axis=1).sum() / 0.2), 50)); C = np.c_[sx(q), sy(q)]; C[0], C[-1] = S[0], S[-1]
    return C, np.max([np.min(np.linalg.norm(C - p, axis=1)) for p in S[~hid]])
OC, dO = fit(outer, NK_OUT, ho); IC, dI = fit(inner, NK_IN, hi_, ka); print("anchor miss %.3f mm" % np.min(np.linalg.norm(IC - AN, axis=1)))
# IC, dI = fit(inner, NK_IN, hi_); print('hidden pts outer %d inner %d' % (ho.sum(), hi_.sum()))
# closed polygon: outer from tip X to tip Y, then inner back from Y to X (drop duplicated tips)
if np.linalg.norm(OC[-1] - IC[0]) < np.linalg.norm(OC[-1] - IC[-1]): poly = np.r_[OC, IC[1:-1]]
else: poly = np.r_[OC, IC[::-1][1:-1]]
if np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]) < 0: poly = poly[::-1]
def curv(C):
    d1 = np.gradient(C, axis=0); d2 = np.gradient(d1, axis=0); return (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.linalg.norm(d1, axis=1) ** 3
sc = lambda C: int(np.sum(np.diff(np.sign(curv(C)[3:-3])) != 0))
print("outer knots %d max dev %.2f mm, curvature sign changes %d | inner knots %d max dev %.2f mm, sign changes %d | %d pts" % (NK_OUT, dO, sc(OC), NK_IN, dI, sc(IC), len(poly)))
F["moon_poly"] = poly.tolist(); F["_note"] = __doc__ + "\n" + F.get("_note", "")
json.dump(F, open("a17y_frame.json", "w"), indent=1)
from PIL import Image, ImageDraw
s = 20; img = Image.new("RGB", (40 * s, 40 * s), "white"); dr = ImageDraw.Draw(img); T = lambda p: (20 * s - p[0] * s, 22 * s - p[1] * s)
dr.polygon([T(p) for p in poly], outline=(0, 0, 0), fill=(240, 210, 120)); dr.line([T(p) for p in P] + [T(P[0])], fill=(255, 0, 0))
bx, by = F["ball2d"]; r = F["R_ORB"]; dr.ellipse([T((bx + r, by + r)), T((bx - r, by - r))], outline=(200, 0, 0), width=2)
img.save("renders/a17y_outline_smooth.png")
