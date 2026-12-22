"""t17_lowlid.py IN.npz OUT.npz [BAND=0.25] : r8e, owner circles (b) / (d) on compare_same_scale (2026-12-21): the lower edge of the
white / iris along the LOWER lid must be ONE clean smooth curve from corner to corner (the art), following the clay.
Per eye (env ONLY=lr), face frame, 100 px/mm, front surface:
  1. clay lid margin per column: scanning DOWN from the iris centre row, the first pixel whose face normal turns up (n . up > UPT, the top
     of the lower-lid rim) = the margin; columns between the corners only;
  2. ONE smooth curve: robust degree-4 fit in t = position along the corner chord, pinned at both sculpted corners (3 refits, the
     worst 15 % dropped), printed with its residual to the clay margin;
  3. conforming cut along the curve (face_trace.cut_split via f3), then inside a BAND mm strip either side of it:
     below the curve -> skin (white, and iris black, on the lid rim become skin); above it -> white, or black inside the disc iris circle
     (skin there becomes eye).  The lash band, the corners and everything outside the strip are not touched."""
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
os.environ.setdefault("IRIS_DA", "0.46")
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
BAND = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25; UPT = float(os.environ.get("UPT", 0.25)); ONLY = os.environ.get("ONLY", "lr")
dj = json.load(open(os.environ["DISC"])); IR = float(os.environ.get("IRIS_R", 0.92)); TRIM = float(os.environ.get("TRIM", 0.25))
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
o, eu, ev, en = fgrid.frame(); PPM = 100
def fnormals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
curves = {}; rep = {}
for s in ONLY:
    (ai, bi), (ao, bo) = f3.EYES[s]["inner"], f3.EYES[s]["outer"]; ca, cb = dj[s]["disc_fit"]["a"], dj[s]["disc_fit"]["b"]
    a0, a1 = min(ai, ao) - 0.3, max(ai, ao) + 0.3; b0, b1 = min(bi, bo) - 1.6, max(bi, bo) + 1.6
    C = V[F].mean(1); q = C - o; keep = (np.abs(q @ eu - 0.5 * (ai + ao)) < 4) & (np.abs(q @ ev - 0.5 * (bi + bo)) < 2.5) & (np.linalg.norm(q, axis=1) < 16)
    g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, PPM); fid = g["fid"]; ok = fid >= 0
    N = fnormals(V, F); nup = np.where(ok, (N[np.clip(fid, 0, None)] @ ev), np.nan); A = g["a"][0]; B = g["b"][:, 0]
    tt = (A - ai) / (ao - ai); cols = np.flatnonzero((tt > TRIM / 2) & (tt < 1 - TRIM / 2))
    i0 = int(np.argmin(np.abs(B - cb))); xs, ys = [], []
    lab = np.where(ok, L[np.clip(fid, 0, None)], -1); nclay = 0
    for j in cols:
        col = nup[:, j]; lc = lab[:, j]
        # painted lower edge: lowest pixel of the eye run (white / iris) going down from the iris centre row
        i = i0
        while i < len(B) - 1 and lc[i] not in (1, 2): i += 1
        while i < len(B) - 1 and lc[i + 1] in (1, 2): i += 1
        pb = B[i] if lc[i] in (1, 2) else np.nan; cbm = np.nan
        for k in range(i0, min(len(B) - 1, i0 + int(1.6 * PPM))):          # rows go DOWN with k; skip the iris dish (its lower wall faces up)
            if np.hypot(A[j] - ca, B[k] - cb) < 0.80: continue
            if np.isfinite(col[k]) and col[k] > UPT: cbm = B[k]; break
        y = cbm if (np.isfinite(cbm) and np.isfinite(pb) and abs(cbm - pb) < 0.15) else pb
        nclay += int(np.isfinite(cbm) and np.isfinite(pb) and abs(cbm - pb) < 0.15)
        if np.isfinite(y): xs.append(A[j]); ys.append(y)
    print(s, "columns from the clay margin", nclay, "of", len(cols))
    xs, ys = np.array(xs), np.array(ys); t = (xs - ai) / (ao - ai)
    # pinned fit: y = line(corners) + t(1-t) * poly2(t)
    base = lambda tq: bi + (bo - bi) * tq; w = np.ones(len(t), bool)
    for it in range(3):
        Mx = np.c_[t * (1 - t), t * t * (1 - t), t ** 3 * (1 - t)][w]; coef, *_ = np.linalg.lstsq(Mx, (ys - base(t))[w], rcond=None)
        fit = base(t) + np.c_[t * (1 - t), t * t * (1 - t), t ** 3 * (1 - t)] @ coef; r = np.abs(ys - fit); w = r <= np.percentile(r, 85)
    curves[s] = (ai, bi, ao, bo, coef)
    rep[s] = dict(columns=int(len(xs)), fit_residual_p50_p90_mm=[round(float(np.percentile(r, 50)), 3), round(float(np.percentile(r, 90)), 3)], lowest_point_b=round(float(fit.min()), 3))
    print(s, rep[s])
def curve_b(s, a):
    ai, bi, ao, bo, coef = curves[s]; t = (a - ai) / (ao - ai); return bi + (bo - bi) * t + np.c_[t * (1 - t), t * t * (1 - t), t ** 3 * (1 - t)] @ coef, t
# conforming cut
names = list(extra.keys()); arrs = [L] + [extra[k] for k in names if len(extra[k]) == len(F)]; fk = [k for k in names if len(extra[k]) == len(F)]
for s in curves:
    q = V - o; aV, bV, hV = q @ eu, q @ ev, q @ en; cbv, tv = curve_b(s, aV)
    C = V[F].mean(1); qc = C - o; ai, bi, ao, bo, _ = curves[s]
    keep = (np.abs(qc @ eu - 0.5 * (ai + ao)) < 4) & (np.abs(qc @ ev - 0.5 * (bi + bo)) < 2.5) & (np.linalg.norm(qc, axis=1) < 16)
    g = fgrid.grid(V, F, keep, o, eu, ev, en, min(ai, ao) - 0.3, max(ai, ao) + 0.3, min(bi, bo) - 1.6, max(bi, bo) + 1.6, 50)
    hm = fgrid.sample(np.where(np.isfinite(g["h"]), g["h"], -99.0), g, V, -99)
    vm = np.flatnonzero((tv > float(os.environ.get("T0", 0.03)) - 0.02) & (tv < 1.02 - float(os.environ.get("T0", 0.03))) & (np.abs(bV - cbv) < BAND + 0.1) & (hV > hm - 0.35))
    sv = np.full(len(V), np.nan); sv[vm] = bV[vm] - cbv[vm]
    V, F, arrs, ncut = f3.cut_split(V, F, sv, arrs, tmin=0.06); rep[s]["cuts"] = int(ncut)
L = arrs[0]; was = L.copy(); C = V[F].mean(1); qc = C - o; ac, bc, hc = qc @ eu, qc @ ev, qc @ en; A1 = f3.areas(V, F)
for s in curves:
    ai, bi, ao, bo, _ = curves[s]; cbc, tc = curve_b(s, ac); ca, cb = dj[s]["disc_fit"]["a"], dj[s]["disc_fit"]["b"]
    keep = (np.abs(ac - 0.5 * (ai + ao)) < 4) & (np.abs(bc - 0.5 * (bi + bo)) < 2.5) & (np.linalg.norm(qc, axis=1) < 16)
    g = fgrid.grid(V, F, keep, o, eu, ev, en, min(ai, ao) - 0.3, max(ai, ao) + 0.3, min(bi, bo) - 1.6, max(bi, bo) + 1.6, 50)
    hm = fgrid.sample(np.where(np.isfinite(g["h"]), g["h"], -99.0), g, C, -99)
    inI = np.hypot(ac - ca, bc - cb) < IR
    zone = (tc > float(os.environ.get("T0", 0.03))) & (tc < 1 - float(os.environ.get("T0", 0.03))) & (np.abs(bc - cbc) < BAND) & (hc > hm - 0.3) & (bc < cb)
    BDN = float(os.environ.get("BAND_DN", 0.6))
    zdn = (tc > float(os.environ.get("T0", 0.03))) & (tc < 1 - float(os.environ.get("T0", 0.03))) & (bc < cbc) & (cbc - bc < BDN) & (hc > hm - 0.6) & (bc < cb)
    below = zdn & ((L == 2) | ((L == 1) & inI))                                # white on the lid rim (the grey sliver) -> skin
    # white on the eyeball BEHIND the lower lid (hidden from the face front, seen from the world front / below as a white sliver under the rim)
    pocket = (tc > float(os.environ.get("T0", 0.03))) & (tc < 1 - float(os.environ.get("T0", 0.03))) & (bc < cbc + 0.05) & (cbc - bc < 1.0) & (hc < hm - 0.05) & (hc > hm - 1.5) & ((L == 2) | ((L == 1) & inI))
    rep[s]["pocket_white->skin_mm2"] = round(float(A1[pocket].sum()), 4); below = below | pocket
    # above the curve: eye, at ANY depth (the skin left on the eyeball slope under the rim shows from the world front as a skin strip with a
    # white sliver below it); only the strip ABOVE_MM above the curve, only skin / white / iris faces
    zab = (tc > float(os.environ.get("T0", 0.03))) & (tc < 1 - float(os.environ.get("T0", 0.03))) & (bc >= cbc) & (bc - cbc < float(os.environ.get("ABOVE_MM", 0.3))) & (hc > hm - 1.0) & (bc < cb)
    above = zab & ((L == 0) | (L == 2) | ((L == 1) & inI))
    L[below] = 0; L[above & inI] = 1; L[above & ~inI] = 2
    rep[s]["eye->skin_below_mm2"] = round(float(A1[below & (was != 0)].sum()), 4); rep[s]["skin->eye_above_mm2"] = round(float(A1[above & (was == 0)].sum()), 4)
    print(s, rep[s])
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k, arr in zip(fk, arrs[1:]): out[k] = arr
for k in names:
    if k not in out: out[k] = extra[k]
np.savez(sys.argv[2], **out); json.dump({s: dict(rep[s], coef=[float(x) for x in curves[s][4]]) for s in curves}, open(sys.argv[2] + ".json", "w"), indent=1)
