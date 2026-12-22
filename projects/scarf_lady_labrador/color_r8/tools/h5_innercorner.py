"""h5_innercorner.py IN.npz OUT.npz DEBUG.jpg : r8i, inner corners by DESIGN (not bare_edge --fix: its clay targets there painted whole
corner whites black, h4 test).
(1) her LEFT eye inner corner (face frame u 3.9..5.4, v -0.4..0.8): lash start = the band's own convex hull over its first 0.5 mm (fills the
    square notch: one straight taper from the corner white point), white = the white smoothed (gaussian 0.06 mm), both cut into the triangles.
    Faces change only between skin / white / black inside the window, front faces only.
(2) her RIGHT eye inner-corner knob (clay bump beside the lash tip, centre KNOB u,v): skin vertices within KR mm, not on eyeball (white) or
    black faces, ironed (uniform Laplace, 25 steps, lambda 0.5, border fixed) = men.py's "iron" step.  Labels unchanged there.
Env PPM (250), KNOB "-1.92,0.0", KR (0.45)."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/projects/couple_gown_sherwani/color_r8"); import hmap
sys.path.insert(0, str(fgrid.ROOT / "scripts")); from face_trace import cut_split  # noqa
PPM = int(os.environ.get("PPM", 250)); a0, a1, b0, b1 = 3.9, 5.4, -0.4, 0.8
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
o, eu, ev, en = fgrid.frame(); rep = {}
C = V[F].mean(1); q = C - o
keep = (q @ eu > a0 - 1) & (q @ eu < a1 + 1) & (q @ ev > b0 - 1) & (q @ ev < b1 + 1) & (np.abs(q @ en) < 6)
g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, PPM); fid = g["fid"]; ok = fid >= 0
lab = np.where(ok, L[np.clip(fid, 0, None)], -1); B0 = lab == 1; W0 = lab == 2
# lash start: convex hull of the band's first 0.5 mm (from its innermost pixel)
ys, xs = np.nonzero(B0); umin = xs.min(); sel = xs < umin + 0.5 * PPM
hull = cv2.convexHull(np.c_[xs[sel], ys[sel]].astype(np.int32)); H = np.zeros(B0.shape, np.uint8); cv2.fillConvexPoly(H, hull, 1)
BN = (B0 | H.astype(bool)) & ok
BN = ndi.gaussian_filter(BN.astype(np.float32), 0.03 * PPM) > 0.5; BN |= B0 & ~ndi.binary_erosion(np.ones_like(B0), iterations=3)   # border px keep old
WN = (ndi.gaussian_filter(W0.astype(np.float32), 0.06 * PPM) > 0.5) & ~BN & ok
hfill = np.where(np.isfinite(g["h"]), g["h"], -99.0)
win = lambda P_: (((P_ - o) @ eu) > a0 + 0.02) & (((P_ - o) @ eu) < a1 - 0.02) & (((P_ - o) @ ev) > b0 + 0.02) & (((P_ - o) @ ev) < b1 - 0.02)
fk = [k for k in extra if len(extra[k]) == len(F)]
for nm, M in (("black", BN), ("white", WN)):
    SD = hmap.sdf_of(M, PPM, 0.03 * PPM)
    hV = (V - o) @ en; hm = fgrid.sample(hfill, g, V, -99); vm = np.flatnonzero(win(V) & (hV > hm - 0.2))
    sv = np.full(len(V), np.nan); sv[vm] = fgrid.sample(SD.astype(np.float64), g, V[vm], 9.0); sv[vm[np.abs(sv[vm]) > 0.12]] = np.nan
    arrs = [L] + [extra[k] for k in fk]; V, F, arrs, n = cut_split(V, F, sv, arrs, tmin=0.06); L = arrs[0]
    for k, arr in zip(fk, arrs[1:]): extra[k] = arr
    rep["cut_" + nm] = int(n)
C = V[F].mean(1); hc = (C - o) @ en; hmc = fgrid.sample(hfill, g, C, -99); front = win(C) & (hc > hmc - 0.2) & np.isin(L, (0, 1, 2))
sb = fgrid.sample(hmap.sdf_of(BN, PPM, 0.03 * PPM).astype(np.float64), g, C, 9.0); sw = fgrid.sample(hmap.sdf_of(WN, PPM, 0.03 * PPM).astype(np.float64), g, C, 9.0)
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
newL = L.copy(); newL[front & (sb < 0)] = 1; newL[front & (sb >= 0) & (sw < 0)] = 2; newL[front & (sb >= 0) & (sw >= 0)] = 0
ch = newL != L
for a in (0, 1, 2):
    for b in (0, 1, 2):
        if a != b and (ch & (L == a) & (newL == b)).any(): rep[f"L_inner {a}->{b} mm2"] = round(float(A[ch & (L == a) & (newL == b)].sum()), 3)
L = newL
pal = np.array([[168, 186, 230], [32, 28, 28], [242, 244, 244]] + [[200, 200, 200]] * 6, np.uint8)
im0 = pal[np.clip(lab, 0, 8)]; im0[~ok] = 255; im1 = pal[np.where(BN, 1, np.where(WN, 2, 0))]; im1[~ok] = 255
# (2) the knob beside her right eye's lash tip
ku, kv = [float(t) for t in os.environ.get("KNOB", "-1.92,0.0").split(",")]; KR = float(os.environ.get("KR", 0.45))
qv = V - o; du = qv @ eu - ku; dv = qv @ ev - kv; hv = qv @ en
near = np.hypot(du, dv) < KR + 0.3
bad = np.zeros(len(V), bool); bad[F[np.isin(L, (1, 2))].ravel()] = True
# front surface only: within 0.6 mm of the highest vertex in the disc
inn = np.hypot(du, dv) < KR; hmax = np.percentile(hv[inn], 98)
mv = np.flatnonzero(inn & ~bad & (hv > hmax - 0.8))
N = len(V); e = np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=0)
G = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(N, N)).tocsr()[mv]; dg = np.asarray(G.sum(1)).ravel()[:, None]
lam = 0.5 * np.clip((KR - np.hypot(du[mv], dv[mv])) / 0.15, 0, 1)[:, None]; V0 = V.copy()
for _ in range(int(os.environ.get("ITERS", 25))): V[mv] += lam * (G @ V / dg - V[mv])
d = np.linalg.norm(V - V0, axis=1); rep["knob_moved_vertices"] = int((d > 0).sum()); rep["knob_move_max_mm"] = round(float(d.max()), 3)
rep["knob_eyeball_or_black_vertices_moved"] = int((bad & (d > 0)).sum())
print(json.dumps(rep))
cv2.imwrite(sys.argv[3], np.hstack([im0, im1]))
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k in extra: out[k] = extra[k]
np.savez(sys.argv[2], **out); json.dump(rep, open(sys.argv[2] + ".json", "w"))
