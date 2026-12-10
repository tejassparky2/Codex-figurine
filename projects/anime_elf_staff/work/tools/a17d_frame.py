"""A17d: frame for the Blender parts (same placement as A17c): orb centre O, crescent axes, bow knot -> a17d_frame.json"""
import json, numpy as np
G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"])
o_ = json.load(open("a5_orb.json")); O = np.array(o_["centre"]); R_ORB = float(o_["R"])
N_TOP = m + 62.8 * d; up_c = O - N_TOP; up_c /= np.linalg.norm(up_c)
lat0 = np.array([-1.0, 0, 0]); e_lat = lat0 - (lat0 @ up_c) * up_c; e_lat /= np.linalg.norm(e_lat); n_c = np.cross(e_lat, up_c)
T_BOW = 88.37 - 0.17 * 141.94; Pk = m + T_BOW * d
K0p = Pk - n_c * 2.9; n_f = -n_c
if (K0p - Pk)[1] > 0: K0p = Pk + n_c * 2.9; n_f = n_c
# moon outline: outer circle (0, LIFT) R_O; inner circle (DX, C) R_I = C + 4.25 (6 mm wide at the bottom)
LIFT, R_O, DX = 1.4, 11.65, -1.3
def tips(C):
    R_I = C + 4.25; c1, c2 = np.array([0, LIFT]), np.array([DX, C]); dd = np.linalg.norm(c2 - c1)
    a = (R_O ** 2 - R_I ** 2 + dd ** 2) / (2 * dd); h = np.sqrt(max(R_O ** 2 - a ** 2, 0)); p = c1 + a * (c2 - c1) / dd; q = np.array([-(c2 - c1)[1], (c2 - c1)[0]]) / dd
    return R_I, p + h * q, p - h * q
for C in np.arange(4.0, 12.0, 0.5):
    R_I, A, B_ = tips(C); print("C %.1f R_I %.2f tips %s %s" % (C, R_I, A.round(2), B_.round(2)))
C = 5.5; R_I, A, B_ = tips(C)
json.dump(dict(O=O.tolist(), R_ORB=R_ORB, e_lat=e_lat.tolist(), up_c=up_c.tolist(), n_c=n_c.tolist(), n_f=n_f.tolist(), K0p=K0p.tolist(),
               LIFT=LIFT, R_O=R_O, DX=DX, C=C, R_I=R_I, tips=[A.tolist(), B_.tolist()]), open("a17d_frame.json", "w"), indent=1)
print("chosen C", C, "R_I %.2f" % R_I, "tips (x=left, y=up, from the orb centre)", A.round(2), B_.round(2))
# crescent outline (x = viewer's left, y = up, origin = orb centre): outer arc through the bottom, inner arc back
def ang(p, c): return np.arctan2(p[1] - c[1], p[0] - c[0])
cO, cI = np.array([0, LIFT]), np.array([DX, C])
tipR, tipL = (A, B_) if A[0] < B_[0] else (B_, A)
def through_bottom(q0, q1, n=160):
    for qq in (q1, q1 + 2 * np.pi, q1 - 2 * np.pi):
        a_ = np.linspace(q0, qq, n)
        if np.any(np.abs(((a_ + np.pi / 2) + np.pi) % (2 * np.pi) - np.pi) < 0.05): return a_
    raise SystemExit("no arc through the bottom")
outer = [cO + R_O * np.array([np.cos(q), np.sin(q)]) for q in through_bottom(ang(tipR, cO), ang(tipL, cO))]
inner = [cI + R_I * np.array([np.cos(q), np.sin(q)]) for q in through_bottom(ang(tipL, cI), ang(tipR, cI))]
poly = outer + inner[1:-1]
ys_in = [p[1] for p in inner]; print("inner arc min y %.2f (should be about -4.25)" % min(ys_in), "outer min y %.2f" % min(p[1] for p in outer))
fr = json.load(open("a17d_frame.json")); fr["moon_poly"] = [list(map(float, p)) for p in poly]; json.dump(fr, open("a17d_frame.json", "w"), indent=1)
