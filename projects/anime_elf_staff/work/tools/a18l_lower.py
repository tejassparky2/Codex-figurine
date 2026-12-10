"""A18l: smooth the LOWER eye edges of both eyes (owner: "Smooth the lower eye edges of that space of both eyes they looks jagged").
Front face-frame grid per eye (60 px/mm). Rays from the iris centre every 0.5 deg below the centre line: r_w = outer edge of the
sclera white, r_b = outer edge of the lash black lying on it (runs >= 4 samples of 0.01 mm, so specks/bites do not count).
Each edge -> ONE robust LSQ cubic spline r(phi) (5 interior knots, 2 outlier passes), anchored (weight 8) on the untouched edge
in the end bins so it joins tangentially. eye_L: two segments split by the owner's hero-camera line (A18j/A18k cut stays straight):
outer = white | black band | skin, nose = white | skin. eye_R: white | thin lash | skin, the lash rebuilt as r_w + 0.42 mm tapering
to 0 over TAPER deg at its inner end (drips and white bites removed). Faces near the edges (front surface +-0.6 mm, any depth)
are cut along the curves (conforming split) and relabelled by side. Guards: iris, catchlight, above the centre line unchanged.
python tools/a18l_lower.py IN OUT"""
import sys, json
from pathlib import Path
import numpy as np
from scipy.interpolate import LSQUnivariateSpline
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools")); sys.path.insert(0, "tools")
import rv, hmap
from pipeline import conforming_cut as CC
from a18l_front import front
SK, BK, WH = 0, 1, 2; PPM = 60; LASH_R, TAPER, END = 0.42, 12.0, 12.0
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
EXTRA = [k for k in z.files if k not in ("v", "f", "l")]; ARR = [z[k] for k in EXTRA] + [np.arange(len(F))]; lb0 = lb.copy()
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; INFO = {}
# owner line (hero art-angle camera), as in a18j_cut
sz = np.load("staff_a17z.npz"); AV = np.vstack([V, sz["v"]]); lo, hi = AV.min(0), AV.max(0); cam = rv.cam_at((lo + hi) / 2, float(hi[2] - lo[2]) / 2 * 1.04, -20, 0, 1400, 2400)
ce, cf, cs_, cu = (np.array(x, float) for x in (cam.eye, cam.f, cam.s, cam.u)); fpx = 1200 / np.tan(cam.fov / 2)
P1, P2 = np.array([588., 920.]), np.array([614., 1019.]); dl = (P2 - P1) / np.linalg.norm(P2 - P1); nl = np.array([dl[1], -dl[0]]); nl = nl if nl[0] > 0 else -nl
def side(P):
    r = P - ce; zc = r @ cf; return (np.c_[700 + fpx * (r @ cs_) / zc, 1200 - fpx * (r @ cu) / zc] - P1) @ nl
def rays(LB, ic, Ri, phis, half=8.0, lid=False):
    rr = np.arange(Ri + 0.08, Ri + 4.0, 0.01); out = np.full((len(phis), 4), np.nan)            # r_w, r_b, first label after white
    for i, p in enumerate(np.radians(phis)):
        a = np.cos(p) * rr; b = np.sin(p) * rr; jj = ((a + half) * PPM).astype(int); ii = ((half - b) * PPM).astype(int)
        ok = (jj >= 0) & (jj < LB.shape[1]) & (ii >= 0) & (ii < LB.shape[0]); L = np.where(ok, LB[np.clip(ii, 0, LB.shape[0] - 1), np.clip(jj, 0, LB.shape[1] - 1)], -1)
        def first_not(lab, s):
            for k in range(s, len(L) - 4):
                if (L[k:k + 4] != lab).all(): return k
            return None
        if lid:
            for k3 in range(0, len(L) - 4):
                if (L[k3:k3 + 4] == SK).all(): out[i, 3] = rr[k3]; break
        k = first_not(WH, 0)
        if k is None: continue
        out[i, 0] = rr[k]; out[i, 2] = L[k]
        if L[k] == BK:
            k2 = first_not(BK, k)
            if k2 is not None: out[i, 1] = rr[k2]
    return out
def fit(ph, y, w, nk=5):
    ok = np.isfinite(y); x, y, w = ph[ok], y[ok], w[ok].copy()
    kn = np.linspace(x.min(), x.max(), nk + 2)[1:-1]; sp = LSQUnivariateSpline(x, y, kn, w=w, k=3)
    for _ in range(2):
        res = np.abs(sp(x) - y); mad = np.median(res) + 1e-3; w = np.where((res > 3 * mad + 0.05) & (w < 5), 0.01, w); sp = LSQUnivariateSpline(x, y, kn, w=w, k=3)
    return sp, x, y, w
nF = len(F); FIELDS = []; T_IN = None
def thick_fn(T, th_in):                      # theta = angle from the OUTER horizontal, downwards (deg); lash tapers to 0 at th_in
    return lambda th: T * np.clip((th_in - th) / TAPER, 0, 1) ** 0.5
# eye_R first: measure its lash (inner end angle, width), smooth its edges, stop before the wing
e = EJ["eye_R"]; icR = np.array(e["iris_c_ab"]); RiR = float(e["iris_r"]); LB, g = front(V, F, lb, "eye_R")
phis = np.arange(-179.75, 0, 0.5); R = rays(LB, icR, RiR, phis); th = -phis
lt = R[:, 1] - R[:, 0]; hasb = (R[:, 2] == BK) & np.isfinite(lt)
th_in = float(th[hasb & (th < 150)].max()); lash = hasb & (th < th_in)
wing = lash & (lt > 1.0) & (th < 60); th_w = float(th[wing].max()) + 2 if wing.any() else 6.0
T = float(np.median(lt[lash & (th > th_w)])); T = float(np.clip(T, 0.35, 0.5))
INFO.update(eye_R_lash_inner_theta=round(th_in, 1), eye_R_wing_theta=round(th_w, 1), lash_width_mm=round(T, 3))
rngR = (th > th_w) & (th < 174); anc = rngR & ((th < th_w + 6) | (th > 168)); wt = np.where(anc, 8.0, 1.0)
spw, *_ = fit(phis[rngR], R[rngR, 0], wt[rngR]); INFO["eye_R_rw_rms"] = round(float(np.nanstd(spw(phis[rngR]) - R[rngR, 0])), 3)
tkR = thick_fn(T, th_in)
FIELDS.append(dict(eye="eye_R", ic=icR, Ri=RiR, lo=-174.0, hi=-th_w, rw=spw, rb=lambda p, spw=spw: spw(p) + tkR(-p)))
# eye_L: band -> white, white to the lid edge, thin lash inside the lid edge with eye_R's angles and width
e = EJ["eye_L"]; icL = np.array(e["iris_c_ab"]); RiL = float(e["iris_r"]); LB, g = front(V, F, lb, "eye_L")
RL = rays(LB, icL, RiL, phis, lid=True); thL = phis + 180
rngL = (thL > 15) & (thL < 174); anc = rngL & ((thL < 21) | (thL > 168)); wt = np.where(anc, 8.0, 1.0)
spl, *_ = fit(phis[rngL], RL[rngL, 3], wt[rngL]); INFO["eye_L_lid_rms"] = round(float(np.nanstd(spl(phis[rngL]) - RL[rngL, 3])), 3)
tkL = thick_fn(T, th_in)
FIELDS.append(dict(eye="eye_L", ic=icL, Ri=RiL, lo=-165.0, hi=-6.0, rw=lambda p, spl=spl: spl(p) - tkL(p + 180), rb=spl, full=True))
INFO["segments"] = [(r["eye"], round(float(r["lo"]), 1), round(float(r["hi"]), 1)) for r in FIELDS]
# faces to touch: below the centre line, within 1.3 mm outside r_w .. 0.6 inside, on the front surface
def polar(Cf, ic):
    rl = Cf - o; a, b = rl @ eu - ic[0], rl @ ev - ic[1]; return np.hypot(a, b), np.degrees(np.arctan2(b, a))
def target(Cf, lb_):
    T = np.full(len(Cf), -1); rl = Cf - o
    for rec in FIELDS:
        r, ph = polar(Cf, rec["ic"]); sel = (ph >= rec["lo"]) & (ph <= rec["hi"]) & (r > rec["Ri"] + 0.25) & np.isin(lb_, (SK, BK, WH))
        idx = np.where(sel)[0]; rw = rec["rw"](ph[idx]); rb = rec["rb"](ph[idx]) if rec["rb"] is not None else rw
        near = ((r[idx] > rw - 0.6) | rec.get("full", False)) & (r[idx] < np.maximum(rb, rw) + 0.9); idx, rw, rb = idx[near], rw[near], rb[near]
        T[idx] = np.where(r[idx] < rw, WH, np.where(r[idx] < rb, BK, SK))
    return T
Cf = V[F].mean(1)
# front-surface depth gate (front heightmap per eye, +-0.6 mm)
def surf_ok(Cf):
    ok = np.full(len(Cf), 99.0)
    for nm in ("eye_L", "eye_R"):
        ic = np.array(EJ[nm]["iris_c_ab"]); rl = V[F].mean(1) - o
        keep = (np.abs(rl @ eu - ic[0]) < 9.5) & (np.abs(rl @ ev - ic[1]) < 9.5) & (rl @ en > -8)
        gg = hmap.grid(V, F, keep, o, eu, ev, en, ab=tuple(ic), half=8.0, ppm=30); h = np.where(gg["fid"] >= 0, gg["h"], -99.0)
        ok = np.minimum(ok, np.abs((Cf - o) @ en - hmap.sample(h, gg, Cf, -99.0)))
    return ok
T0 = target(Cf, lb); dS = surf_ok(Cf); act = (T0 >= 0) & ((dS < 0.6) | ((dS < 2.5) & (lb == BK)))   # off the front surface: only black may change (side-facing band/drips; hair stays)
vs = np.unique(F[act].ravel())
for key in ("rw", "rb"):
    sv = np.full(len(V), np.nan)
    for rec in FIELDS:
        if rec[key] is None: continue
        r, ph = polar(V[vs], rec["ic"]); m = (ph >= rec["lo"]) & (ph <= rec["hi"])
        sv[vs[m]] = r[m] - rec[key](ph[m])
    actF = np.zeros(len(F), bool); actF[:len(act)] = act
    V, F, arrs, nc = CC.split(V, F, sv, [lb, actF.astype(np.int8)] + ARR); lb, act, ARR = arrs[0], arrs[1].astype(bool), list(arrs[2:]); INFO[f"cut_{key}"] = int(nc)
    vs = np.unique(F[act].ravel())
ORIG = ARR[-1]; ARR = ARR[:-1]; Cf = V[F].mean(1)
T = target(Cf, lb); m = act & (T >= 0); lb[m] = T[m]
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
ch = lb != lb0[ORIG]
for nm in ("eye_L", "eye_R"):
    ic = np.array(EJ[nm]["iris_c_ab"]); r, ph = polar(Cf, ic); Ri = EJ[nm]["iris_r"]; near = r < 9
    INFO[f"{nm}_changed_mm2"] = {f"{a}->{b}": round(float(ar[ch & near & (lb0[ORIG] == a) & (lb == b)].sum()), 3) for a in (0, 1, 2) for b in (0, 1, 2) if a != b}
    INFO[f"DIFF_{nm}_above_centre"] = int((ch & near & (ph > 0)).sum()); INFO[f"DIFF_{nm}_iris"] = int((ch & (r < Ri + 0.05)).sum())
INFO["DIFF_other_labels"] = int((ch & ~np.isin(lb0[ORIG], (0, 1, 2))).sum())
print(INFO, flush=True)
d = dict(v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16)); d.update({k: x for k, x in zip(EXTRA, ARR)}); np.savez(sys.argv[2], **d)
json.dump(INFO, open("a18l_lower.json", "w"), indent=1, default=str)
