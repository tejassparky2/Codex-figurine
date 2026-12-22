"""t10_disc.py MESH.npz OUTDIR : r8d, find the SCULPTED iris disc on each eyeball (owner circled the clay of both eyes, "It had right",
2026-12-20; same lesson as the couple bust bride 2026-12-16: the paint must follow the sculpted iris discs).
Per eye: eyeball pixels of a face-frame height map (100 px/mm; faces painted white / iris inside the designed almond, seen face-on)
-> sphere fit (least squares) -> residual height map (mm, + = proud of the sphere) and its Laplacian -> pictures
OUTDIR/disc_<eye>.png (clay | residual | curvature, with the fitted circle) and OUTDIR/disc.json.
Circle fit: pixels of the disc = residual above the eyeball's own median by THR (the dome or flat stands off the ball); its outline
pixels that are NOT next to the lids (the lids clip the top and bottom) are fitted with a circle (Kasa), refined by RANSAC."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
os.environ.setdefault("IRIS_DA", "0.46")
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
THR = float(os.environ.get("THR", 0.0)); PPM = 100
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
o, eu, ev, en = fgrid.frame(); C0 = V[F].mean(1); keep = np.linalg.norm(C0 - o, axis=1) < 16
res = {}


def kasa(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]; s, *_ = np.linalg.lstsq(A, x * x + y * y, rcond=None); cx, cy = s[0], s[1]; return cx, cy, float(np.sqrt(s[2] + cx * cx + cy * cy))


for s, e in f3.EYES.items():
    (ai, bi), (ao, bo) = e["inner"], e["outer"]; a0, a1 = min(ai, ao) - 0.4, max(ai, ao) + 0.4; b0, b1 = min(bi, bo) - 1.2, max(bi, bo) + 1.4
    g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, PPM); fid = g["fid"]; ok = fid >= 0
    lab = np.where(ok, L[np.clip(fid, 0, None)], -1); ball = (lab == 1) | (lab == 2)
    info = {}; D, R = f3.design_all(g["a"], g["b"], info); alm = D[s]["alm"]
    ball &= ndi.binary_dilation(alm, iterations=int(0.25 * PPM))
    ball = ndi.binary_opening(ball, iterations=2); lb, n = ndi.label(ball); ball = lb == (np.argmax(ndi.sum(ball, lb, range(1, n + 1))) + 1)
    P = o + g["a"][..., None] * eu + g["b"][..., None] * ev + np.nan_to_num(g["h"])[..., None] * en; Q = P[ball]
    A_ = np.c_[2 * Q, np.ones(len(Q))]; sol, *_ = np.linalg.lstsq(A_, (Q * Q).sum(1), rcond=None); c = sol[:3]; r = float(np.sqrt(sol[3] + c @ c))
    for _ in range(3):                      # robust: drop the 20 % worst, refit
        d = np.abs(np.linalg.norm(Q - c, axis=1) - r); k = d < np.percentile(d, 80); A2 = A_[k]; sol, *_ = np.linalg.lstsq(A2, (Q[k] * Q[k]).sum(1), rcond=None); c = sol[:3]; r = float(np.sqrt(sol[3] + c @ c))
    rs = np.full(ball.shape, np.nan); rs[ball] = np.linalg.norm(P[ball] - c, axis=1) - r
    sm = ndi.gaussian_filter(np.nan_to_num(rs), 3) / np.maximum(ndi.gaussian_filter(ball.astype(float), 3), 1e-6); sm[~ball] = np.nan
    lap = ndi.gaussian_laplace(np.nan_to_num(sm), 4); lap[~ball] = np.nan
    inner = ndi.binary_erosion(ball, iterations=int(0.06 * PPM))
    med = float(np.nanmedian(sm[inner])); lo_ = float(np.nanpercentile(sm[inner], 1)); hi_ = float(np.nanpercentile(sm[inner], 99))
    # the sculpted disc is a FLATTENED patch (below the ball sphere: blue in the residual picture, r8d); its rim = the contour at
    # FRAC of the way from the ball level (median) down to the disc floor (1st percentile).  FRAC env, default 0.5.
    FR_ = float(os.environ.get("FRAC", 0.5)); lev = med - FR_ * (med - lo_); disc = inner & (sm < lev)
    lbd, nd = ndi.label(disc); fit = None
    if nd:
        disc = lbd == (np.argmax(ndi.sum(disc, lbd, range(1, nd + 1))) + 1)
        edge = disc & ~ndi.binary_erosion(disc); far = ndi.distance_transform_edt(ball) > 0.10 * PPM   # not at the lids
        ys, xs = np.nonzero(edge & far)
        if len(xs) > 20:
            x = g["a"][ys, xs]; y = g["b"][ys, xs]; best = None; rng = np.random.default_rng(0)
            for _ in range(400):
                i = rng.choice(len(x), 3, replace=False); cx, cy, rr = kasa(x[i], y[i])
                if not (0.4 < rr < 1.6): continue
                inl = np.abs(np.hypot(x - cx, y - cy) - rr) < 0.04
                if best is None or inl.sum() > best[1].sum(): best = ((cx, cy, rr), inl)
            if best is not None:
                fit = kasa(x[best[1]], y[best[1]]); fit = dict(a=round(fit[0], 3), b=round(fit[1], 3), r=round(fit[2], 3), inliers=int(best[1].sum()), edge_px=int(len(x)))
    res[s] = dict(level_mm=round(lev, 4), ball_median_mm=round(med, 4), floor_p01_mm=round(lo_, 4), sphere_c=[round(float(q), 3) for q in c], sphere_r=round(r, 3), resid_p05_p95=[round(float(np.nanpercentile(rs, 5)), 3), round(float(np.nanpercentile(rs, 95)), 3)],
                  ic_design=D[s]["ic"], iris_r_design=round(R, 3), disc_fit=fit)
    # pictures
    clay = fgrid.shade(V, F, g) if hasattr(fgrid, "shade") else np.zeros(ball.shape + (3,), np.uint8)
    def cm(img, lo, hi):
        u = np.clip((np.nan_to_num(img, nan=lo) - lo) / (hi - lo), 0, 1); im = cv2.applyColorMap((u * 255).astype(np.uint8), cv2.COLORMAP_JET); im[~ball] = 40; return im
    lo, hi = np.nanpercentile(sm, 3), np.nanpercentile(sm, 97); l1, l2 = np.nanpercentile(lap, 3), np.nanpercentile(lap, 97)
    tiles = [np.ascontiguousarray(clay[..., ::-1]).astype(np.uint8), cm(sm, lo, hi), cm(-lap, -l2, -l1)]
    for t in tiles:
        if fit:
            cx = int((fit["a"] - g["a0"]) * PPM); cy = int((g["b1"] - fit["b"]) * PPM); cv2.circle(t, (cx, cy), int(fit["r"] * PPM), (0, 0, 255), 1)
        PR = float(os.environ.get("PAINT_R", 0.90)); ic = (fit["a"], fit["b"]) if (fit and os.environ.get("PAINT_AT_FIT")) else D[s]["ic"]
        cv2.circle(t, (int((ic[0] - g["a0"]) * PPM), int((g["b1"] - ic[1]) * PPM)), int(PR * PPM), (0, 200, 0), 1)
    im = np.vstack(tiles); im = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    cv2.putText(im, f"eye {s}: clay | residual to sphere ({lo:.3f}..{hi:.3f} mm) | -laplacian.  red = disc rim fit (half depth), green = painted iris r{float(os.environ.get('PAINT_R', 0.90)):.2f}", (6, 18), 0, .5, (255, 255, 255), 1)
    cv2.imwrite(os.path.join(out, f"disc_{s}.png"), im)
    np.save(os.path.join(out, f"disc_{s}_resid.npy"), sm)
json.dump(res, open(os.path.join(out, "disc.json"), "w"), indent=1); print(json.dumps(res, indent=1))
