"""A17z (coordinator on A17y: the floor under the ball made a Y / pitchfork): INNER edge = ONE ELLIPSE arc through both horn
tips (a circle through both tips missed the visible edge by 2.2 mm rms), its centre fitted only to the VISIBLE inner-edge pixels of the art (a17y outline, points away from the ball and the tips);
the hidden part behind the ball continues the same arc. OUTER edge = A17x cubic spline (6 knots, tips pinned). Ball: A17y
centre/size, moved the least distance (along the arc normal) so it overlaps the arc 0.48 mm. -> a17z_frame.json"""
import json, numpy as np
from scipy import interpolate, optimize
F = json.load(open("a17y_frame_raw.json")); P = np.array(F["moon_poly"]); HID = np.array(F["hidden"]); tips = np.array(F["tips"])
BC = np.array(json.load(open("a17y_frame.json"))["ball2d"]); RB = F["R_ORB"]; OVL = 0.48
iA = int(np.argmin(np.linalg.norm(P - tips[0], axis=1))); iB = int(np.argmin(np.linalg.norm(P - tips[1], axis=1))); n = len(P)
i1 = np.r_[iA:iB + 1] % n if iB > iA else np.r_[iA:iB + n + 1] % n; i2 = np.r_[iB:iA + n + 1] % n if iA < iB else np.r_[iB:iA + 1] % n
cen = P.mean(0); r1 = np.linalg.norm(P[i1] - cen, axis=1).mean(); r2 = np.linalg.norm(P[i2] - cen, axis=1).mean()
outer, inner = (P[i1], P[i2]) if r1 > r2 else (P[i2], P[i1]); hin = HID[i2] if r1 > r2 else HID[i1]
TA, TB = outer[0], outer[-1]
vis = ~hin & (np.linalg.norm(inner - BC, axis=1) > RB + 0.25) & ~((np.linalg.norm(inner - BC, axis=1) < RB + 2.5) & (inner[:, 1] < BC[1] - 0.3 * RB))   # not the contact-shadow edge under the ball & (np.min([np.linalg.norm(inner - t, axis=1) for t in (TA, TB)], 0) > 1.5)
V = inner[vis]; M = (TA + TB) / 2; nn = np.array([-(TB - TA)[1], (TB - TA)[0]]); nn /= np.linalg.norm(nn)
def cost(s): C = M + nn * s; R = np.linalg.norm(TA - C); return np.mean((np.linalg.norm(V - C, axis=1) - R) ** 2)
best = min((optimize.minimize_scalar(cost, bounds=(a, a + 10), method="bounded") for a in np.arange(-40, 40, 10)), key=lambda r: r.fun)
C0 = M + nn * best.x; R0 = float(np.linalg.norm(TA - C0))
def ell(p, a):                       # points of the ellipse at angles a
    cx, cy, ea, eb, th = p; c, s_ = np.cos(th), np.sin(th); x, y = ea * np.cos(a), eb * np.sin(a); return np.c_[cx + c * x - s_ * y, cy + s_ * x + c * y]
def rnorm(p, Q):                     # normalised radius of Q in the ellipse frame
    cx, cy, ea, eb, th = p; c, s_ = np.cos(th), np.sin(th); d = Q - [cx, cy]; x, y = d @ [c, s_], d @ [-s_, c]; return np.sqrt((x / ea) ** 2 + (y / eb) ** 2)
import os; CA = float(os.environ.get('CA', '235')); AN = BC + (RB - OVL) * np.array([-np.cos(np.radians(CA)), np.sin(np.radians(CA))])   # A17z: the arc passes through the contact point (art contact shadow, bottom-left), ball NOT moved
def ecost(p):
    sc = 0.5 * (p[2] + p[3]); return np.mean(((rnorm(p, V) - 1) * sc) ** 2) + 20 * ((rnorm(p, AN[None])[0] - 1) * sc) ** 2 + 2 * np.sum(((rnorm(p, np.array([TA, TB])) - 1) * sc) ** 2)
eb_ = min((optimize.minimize(ecost, [C0[0], C0[1], R0 * f, R0, th], method="Nelder-Mead", options=dict(maxiter=20000, xatol=1e-5, fatol=1e-8)) for f in (0.8, 1.0, 1.25) for th in (0, 0.8, 1.6, 2.4)), key=lambda r: r.fun)
pe = eb_.x; rms = float(np.sqrt(np.mean(((rnorm(pe, V) - 1) * 0.5 * (pe[2] + pe[3])) ** 2)))
def ang_of(Q):
    cx, cy, ea, eb, th = pe; c, s_ = np.cos(th), np.sin(th); d = Q - [cx, cy]; return np.arctan2((d @ [-s_, c]) / eb, (d @ [c, s_]) / ea)
a0, a1 = ang_of(TB), ang_of(TA); am = ang_of(V.mean(0))
def on(a, lo, hi): return ((a - lo) % (2 * np.pi)) <= ((hi - lo) % (2 * np.pi))
ang = a0 + np.linspace(0, (a1 - a0) % (2 * np.pi), 500) if on(am, a0, a1) else a0 - np.linspace(0, (a0 - a1) % (2 * np.pi), 500)
IC = ell(pe, ang); IC[0], IC[-1] = TB, TA
C = pe[:2]; RI = float(0.5 * (pe[2] + pe[3]))
def fit(S, nk):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]; s /= s[-1]
    t = np.r_[[0] * 4, np.linspace(0, 1, nk + 2)[1:-1], [1] * 4]; w = np.ones(len(s)); w[[0, -1]] = 1e4
    sx = interpolate.make_lsq_spline(s, S[:, 0], t, k=3, w=w); sy = interpolate.make_lsq_spline(s, S[:, 1], t, k=3, w=w)
    q = np.linspace(0, 1, 450); Cc = np.c_[sx(q), sy(q)]; Cc[0], Cc[-1] = S[0], S[-1]; return Cc
OC = fit(outer, 6)
poly = np.r_[OC, IC[1:-1]]
if np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]) < 0: poly = poly[::-1]
dd = np.linalg.norm(IC - BC, axis=1); k = int(np.argmin(dd)); ov0 = RB - dd[k]; e = (IC[k] - BC) / dd[k]; mv = ov0 - OVL; BC2 = BC - e * mv   # + = ball moves away from the arc
print("inner ellipse a %.2f b %.2f th %.1f deg; mean R %.2f mm, centre %s, rms to %d visible pts %.3f mm | ball overlap before %.2f -> moved %.2f mm (dir %s) -> %.2f" % (pe[2], pe[3], np.degrees(pe[4]), RI, C.round(2), len(V), rms, ov0, abs(mv), e.round(2), RB - np.min(np.linalg.norm(IC - BC2, axis=1))))
G = json.load(open("a17y_frame.json")); G.update(moon_poly=poly.tolist(), ball2d=BC2.tolist(), pin_dir2d=e.tolist(), inner_arc=dict(ellipse=pe.tolist(), rms_visible=rms, n_visible=int(len(V))),
                                                ball_move_mm=float(abs(mv)), _note=__doc__); G.pop("hidden", None)
json.dump(G, open("a17z_frame.json", "w"), indent=1)
from PIL import Image, ImageDraw
s = 20; img = Image.new("RGB", (40 * s, 40 * s), "white"); dr = ImageDraw.Draw(img); T = lambda p: (20 * s - p[0] * s, 22 * s - p[1] * s)
dr.polygon([T(p) for p in poly], outline=(0, 0, 0), fill=(240, 210, 120)); dr.line([T(p) for p in P] + [T(P[0])], fill=(255, 0, 0))
for p in V: x, y = T(p); dr.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(0, 0, 255))
dr.ellipse([T((BC2[0] + RB, BC2[1] + RB)), T((BC2[0] - RB, BC2[1] - RB))], outline=(200, 0, 0), width=2)
img.save("renders/a17z_outline.png")
