"""Eye rules checker (shared, any job).  Owner 2026-12-14: "checker seems week catching none" (groom: big Pixar iris
and a half-coloured lash passed every check).  Measures each eye of one person on the CLAY + labels, face-on along the
person's head frame (frames.json: origin, right, up, normal, interocular_mm, optional eye_l_3d / eye_r_3d):

  W          clay eye width: the eyeball interior = low-crease component (crease < CREASE_T) round the eye point,
             inside the lid-margin crease ring; clay corners = interior tips + PAD mm (the ring) along 'right'
  iris d/W   iris = largest black component inside the opening; d = its widest row         semi_real FAIL outside 0.40-0.50
  hidden     % of the iris height under the upper lid = (d - visible height) / d            semi_real FAIL < 10 %
  white_above  white px above the iris inside the iris columns (mm2)                         semi_real FAIL > 0.02
  white L/R  white run on the iris centre row on each side (mm)                              FAIL either < 0.2
  catchlight white blob enclosed by the iris                                                 semi_real FAIL if present
  lash cover fraction of the upper lid margin (top edge of the painted opening = white + iris, filled, over the
             columns between the clay corners, ends 3 % trimmed) with lash black (black outside the opening) within
             LASH_TOL mm                                                                     FAIL < 0.95
             (first version used the top of the clay interior: it runs inside the white near the corners and failed a
             correct lash; the painted edge is where a skin gap shows)
  lash holes skin enclosed by lash + opening                                                 FAIL > 0.01 mm2
  lash width perpendicular black run above the margin, p05 ("min") and mean over t 0.10-0.90   FAIL min < 0.38 mm
  symmetry   W, iris d, lash mean width L vs R within 15 %                                   FAIL otherwise
Occluders (glasses) in front of the eye are dropped: faces more than FRONT mm in front of the eye point (along normal),
plus an optional --exclude face mask.  Exit code 1 when any row FAILs.
usage: eye_rules.py IN.npz FRAMES.json WHO [--pid N] [--style semi_real|pixar] [--labels skin,black,white=0,1,2]
                    [--front 1.8] [--exclude mask.npy] [--json out.json] [--png out.png]"""
import sys, json, argparse
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from face_trace import _ortho_raster, _crease_map  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("npz"); ap.add_argument("frames"); ap.add_argument("who")
ap.add_argument("--pid", type=int, default=None); ap.add_argument("--style", default="semi_real")
ap.add_argument("--labels", default="0,1,2"); ap.add_argument("--front", type=float, default=1.8)
ap.add_argument("--exclude"); ap.add_argument("--json"); ap.add_argument("--png")
ap.add_argument("--ppm", type=float, default=80); ap.add_argument("--crease-t", type=float, default=1.0)
ap.add_argument("--pad", type=float, default=0.42); ap.add_argument("--lash-tol", type=float, default=0.15)
a_ = ap.parse_args()
SK, BK, WH = (int(x) for x in a_.labels.split(","))
P = a_.ppm
frs = json.load(open(a_.frames)); fr = frs[a_.who]
pid = a_.pid if a_.pid is not None else list(frs).index(a_.who)
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal")); D = float(fr["interocular_mm"])
z = np.load(a_.npz); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
C = V[F].mean(1)
keep0 = (z["person"] == pid) if "person" in z.files else np.ones(len(F), bool)
if a_.exclude:
    keep0 &= ~np.load(a_.exclude).astype(bool)


def eye_point(k):
    key = f"eye_{k}_3d"
    if key in fr:
        return np.asarray(fr[key], float)
    return o + (-1 if k == "l" else 1) * 0.5 * D * R


def measure(k):
    e = eye_point(k)
    sel = keep0 & (np.linalg.norm(C - e, axis=1) < 0.9 * D) & ((C - e) @ N < a_.front)
    fids = np.flatnonzero(sel)
    hu, hv = 0.55 * D, 0.32 * D
    hm, ids = _ortho_raster(V, F[fids], e, R, U, N, hu, hv, P)
    ok = ids >= 0
    lab = np.where(ok, L[fids[np.maximum(ids, 0)]], -1)
    Hh, Ww = lab.shape
    xs = (np.arange(Ww) + 0.5) / P - hu; ys = hv - (np.arange(Hh) + 0.5) / P      # a per column, b per row
    A2, B2 = np.meshgrid(xs, ys)
    cr = _crease_map(hm, P, 0.04)
    low = (cr < a_.crease_t) & ok
    lb, _ = ndi.label(low)
    ci, cj = Hh // 2, Ww // 2
    if lb[ci, cj] == 0:   # eye point on a crease pixel: nearest interior pixel
        d_, ind = ndi.distance_transform_edt(lb == 0, return_indices=True); ci, cj = ind[0][ci, cj], ind[1][ci, cj]
    inter = lb == lb[ci, cj]
    inter = ndi.binary_fill_holes(inter)
    ia = A2[inter]
    sgn = -1 if k == "l" else 1                         # inner corner = toward the nose = toward -sgn... in head frame
    a_in, a_out = (ia.max(), ia.min()) if sgn < 0 else (ia.min(), ia.max())
    W = abs(a_out - a_in) + 2 * a_.pad
    r = {"W_mm": round(W, 3), "interior_mm2": round(inter.sum() / P ** 2, 3)}
    opening = ndi.binary_dilation(inter, iterations=int(0.06 * P))
    blk = lab == BK; wht = lab == WH
    # iris = largest black component inside the opening
    il, n = ndi.label(blk & opening)
    if n == 0:
        r["iris_d_over_W"] = 0.0; r["error"] = "no iris"; return r, None
    sz = ndi.sum(np.ones_like(il), il, range(1, n + 1)); iris = il == 1 + int(np.argmax(sz))
    iris_f = ndi.binary_fill_holes(iris)
    rows = np.flatnonzero(iris_f.any(1)); widths = iris_f.sum(1) / P
    d = float(widths.max()); vis_h = (rows.max() - rows.min() + 1) / P
    r["iris_d_mm"] = round(d, 3); r["iris_d_over_W"] = round(d / W, 3)
    r["iris_hidden_pct"] = round(100 * max(0.0, d - vis_h) / d, 1)
    cols = np.flatnonzero(iris_f.any(0)); top = rows.min()
    above = wht.copy(); above[top:, :] = False; above[:, :cols.min()] = False; above[:, cols.max() + 1:] = False
    above &= opening
    r["white_above_iris_mm2"] = round(above.sum() / P ** 2, 4)
    crow = int(round(np.average(np.arange(Hh), weights=iris_f.sum(1))))
    wr = wht[crow] & opening[crow]; ic = np.flatnonzero(iris_f[crow])
    left = wr[:ic.min()].sum() / P if len(ic) else 0.0; right = wr[ic.max() + 1:].sum() / P if len(ic) else 0.0
    r["white_sides_mm"] = [round(float(left), 3), round(float(right), 3)]
    holes = iris_f & ~iris & wht
    r["catchlight_mm2"] = round(holes.sum() / P ** 2, 4)
    # painted opening = the white + iris component round the iris (filled); upper lid margin = its top edge per column
    ol, _ = ndi.label(wht | iris_f); ids_ = np.unique(ol[iris_f]); ids_ = ids_[ids_ > 0]
    op = ndi.binary_fill_holes(np.isin(ol, ids_))
    lo_a, hi_a = min(a_in, a_out) - a_.pad, max(a_in, a_out) + a_.pad
    jj = np.flatnonzero(op.any(0) & (xs >= lo_a) & (xs <= hi_a))
    top_i = np.array([np.flatnonzero(op[:, j]).min() for j in jj])
    ta = xs[jj]; t = (ta - ta.min()) / max(ta.max() - ta.min(), 1e-9)
    if a_in > a_out: t = 1 - t
    r["painted_W_mm"] = round(float(ta.max() - ta.min()), 3)
    mk = (t > 0.03) & (t < 0.97); jj, top_i, t = jj[mk], top_i[mk], t[mk]
    lash = blk & ~op
    # the lash = black components (outside the opening) that reach the upper margin; other black in the window
    # (brows, a glasses arm, hair) is not lash (first version counted skin between a glasses arm and the lash as a hole)
    ll, _ = ndi.label(lash)
    mrg = np.zeros_like(lash); mrg[np.maximum(top_i - 1, 0), jj] = True
    near = ndi.binary_dilation(mrg, iterations=max(1, int(a_.lash_tol * P)))
    lid = np.unique(ll[near & lash]); lid = lid[lid > 0]
    lash = np.isin(ll, lid)
    encl = ndi.binary_fill_holes(lash | op) & (lab == SK)
    r["lash_holes_mm2"] = round(encl.sum() / P ** 2, 4)
    dl = ndi.distance_transform_edt(~lash) / P
    cov = dl[np.maximum(top_i - 1, 0), jj] <= a_.lash_tol
    r["lash_cover"] = round(float(cov.mean()), 3)
    # width = 2 x the largest inscribed radius (distance transform of the lash) in a 5-column window above each margin
    # point, up to 0.9 mm (the first version, vertical run x cos(slope), read a 0.40 mm designed band as 0.36)
    edt = ndi.distance_transform_edt(lash) / P
    wd = []
    for j, ti in zip(jj, top_i):
        y0 = max(int(ti - 0.9 * P), 0)
        win = edt[y0:max(ti, y0 + 1), max(j - 2, 0):j + 3]
        wd.append(2 * float(win.max()) if win.size else 0.0)
    wd = np.array(wd); mid = (t > 0.10) & (t < 0.90)
    wm = wd[mid & (wd > 0)] if (mid & (wd > 0)).any() else np.array([0.0])
    r["lash_w_min_p05_mm"] = round(float(np.percentile(wd[mid], 5)), 3) if mid.any() else 0.0
    r["lash_w_mean_mm"] = round(float(wm.mean()), 3)
    vis = np.full(lab.shape + (3,), 200, np.uint8); vis[lab == SK] = (230, 186, 168); vis[blk] = (25, 25, 25); vis[wht] = (250, 250, 250)
    vis[inter ^ ndi.binary_erosion(inter)] = (0, 160, 255)
    for j, ti, c_ in zip(jj, top_i, cov):
        vis[max(ti - 1, 0), j] = (0, 200, 0) if c_ else (255, 0, 0)
    return r, vis


res, pics = {}, []
for k in ("l", "r"):
    res[k], p_ = measure(k)
    if p_ is not None:
        pics.append(p_)
semi = a_.style.startswith("semi")
rows = []


def row(name, val, ok, rule):
    rows.append((name, val, "PASS" if ok else "FAIL", rule))


for k in ("l", "r"):
    m = res[k]
    if "error" in m:
        row(f"{k} iris", m["error"], False, "iris present"); continue
    if semi:
        row(f"{k} iris d/W", m["iris_d_over_W"], 0.40 <= m["iris_d_over_W"] <= 0.50, "0.40-0.50")
        row(f"{k} iris hidden %", m["iris_hidden_pct"], m["iris_hidden_pct"] >= 10, ">= 10")
        row(f"{k} white above iris mm2", m["white_above_iris_mm2"], m["white_above_iris_mm2"] <= 0.02, "<= 0.02")
        row(f"{k} catchlight mm2", m["catchlight_mm2"], m["catchlight_mm2"] == 0, "none (semi_real)")
    row(f"{k} white sides mm", m["white_sides_mm"], min(m["white_sides_mm"]) >= 0.2, "both >= 0.2")
    row(f"{k} lash cover", m["lash_cover"], m["lash_cover"] >= 0.95, ">= 0.95")
    row(f"{k} lash holes mm2", m["lash_holes_mm2"], m["lash_holes_mm2"] <= 0.01, "<= 0.01")
    row(f"{k} lash width min(p05)/mean mm", [m["lash_w_min_p05_mm"], m["lash_w_mean_mm"]], m["lash_w_min_p05_mm"] >= 0.38, "min >= 0.38")
if "error" not in res["l"] and "error" not in res["r"]:
    for key in ("W_mm", "iris_d_mm", "lash_w_mean_mm"):
        x, y = res["l"][key], res["r"][key]
        dv = abs(x - y) / max(x, y, 1e-9)
        row(f"L/R {key}", [float(x), float(y)], dv <= 0.15, "within 15 %")
print(f"eye_rules {a_.npz} {a_.who} ({a_.style})")
for k in ("l", "r"):
    print(f"  {k}: " + json.dumps(res[k]))
print(f"  {'row':34s} {'value':28s} result  rule")
for n_, v_, s_, r_ in rows:
    print(f"  {n_:34s} {str(v_):28s} {s_:5s}   {r_}")
nf = sum(1 for x in rows if x[2] == "FAIL")
print(f"  => {'FAIL' if nf else 'PASS'} ({nf} failing rows)")
if a_.json:
    json.dump({"measure": res, "rows": [list(map(str, x)) for x in rows], "fail": nf}, open(a_.json, "w"), indent=1)
if a_.png and pics:
    from PIL import Image
    h = max(p.shape[0] for p in pics)
    Image.fromarray(np.concatenate([np.pad(p, ((0, h - p.shape[0]), (0, 8), (0, 0)), constant_values=255) for p in pics], 1)).resize(
        (sum(p.shape[1] + 8 for p in pics) * 2 // 2, h)).save(a_.png)
sys.exit(1 if nf else 0)
