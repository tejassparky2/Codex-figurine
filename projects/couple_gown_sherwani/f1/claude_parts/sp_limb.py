"""Small parts: a bare arm (+ its hand) that the fast pass painted with the gown's colour, traced on the sculpt.
  1. axes: one line-complex axis per segment anchor (forearm, upper arm; revaxis.fit_limb); the elbow is the closest
     approach of the two axes.
  2. tube: per segment, a cylindrical first-hit map round the axis (cyl.CylProj: per (t, theta) the face nearest the
     axis = the arm's own surface; a gown or a cape behind / outside it is hidden).  The arm's surface is the
     radius map's robust smooth fit (per row: Fourier order 2 in theta, Cauchy-weighted; rows smoothed along t).
     A vertex is ARM when it is on the first-hit surface (r <= R_hit + tol) and within delta of the fit
     (r <= R_fit + delta): a gown, bodice or cape fused to the arm stands further out and stays.
     The upper end: the last row where the accepted cover is still > cover_min (the shoulder / cape).
  3. hand: beyond the bangle stack's hand-side wall (sp_bangle.detect), the faces of small shape diameter
     (inward ray cone, embree; a fist is 2-5 mm thick, the skirt it rests on > 9 mm) connected to the wrist, inside a
     ball round the wrist.
  4. paint: skin along the union field (conforming cut, cut.split); faces of `from` labels only; specks cleaned.
     The bangle stack itself is left to the bangles feature (run it AFTER this one).
run(d, feat, log) -> d, info"""
import numpy as np, cv2
from scipy import ndimage as ndi
import r6, revaxis, cyl, field, sp_bangle

NAMES = {"skin": 0, "black": 1, "white": 2, "gold": 3, "purple": 4}


def robust_rows(R, rref, ppm, scale=0.15, sm_mm=0.6, order=2, min_cov=0.25):
    """per row a robust Fourier fit of R(theta); coefficient rows smoothed along t -> Rfit (same shape)."""
    Hh, W = R.shape
    th = (np.arange(W) + 0.5) / (rref * ppm)
    B = [np.ones(W)]
    for k in range(1, order + 1):
        B += [np.cos(k * th), np.sin(k * th)]
    B = np.stack(B, 1)
    C = np.full((Hh, B.shape[1]), np.nan)
    for i in range(Hh):
        ok = np.isfinite(R[i])
        if ok.mean() < min_cov:
            continue
        y = R[i, ok]; X = B[ok]
        w = np.ones(len(y))
        # start from a low median so a gown (always further out) does not pull the fit
        c = np.zeros(B.shape[1]); c[0] = np.percentile(y, 30)
        for _ in range(6):
            res = y - X @ c
            w = 1.0 / (1.0 + (res / scale) ** 2)
            w[res > 4 * scale] *= 0.1                 # outward outliers (gown, cape) count less than inward
            Xw = X * w[:, None]
            c = np.linalg.lstsq(Xw.T @ X + 1e-6 * np.eye(len(c)), Xw.T @ y, rcond=None)[0]
        C[i] = c
    ok = np.isfinite(C[:, 0])
    if ok.sum() < 3:
        return np.full(R.shape, np.nan), ok
    rows = np.arange(Hh)
    for j in range(C.shape[1]):
        C[:, j] = np.interp(rows, rows[ok], C[ok, j])
    C = ndi.gaussian_filter1d(C, max(1.0, sm_mm * ppm), axis=0, mode="nearest")
    return C @ B.T, ok


def tube(V, F, cen, ax, t_lo, t_hi, ppm, delta, tol, cover_min, grow_from, log, dbg=None, rmax_f=2.0, open_mm=0.3):
    """per-vertex field (< 0 = arm) for one segment, and the accepted t range."""
    cp = cyl.CylProj(V, F, ax, t_lo, t_hi, ppm, rmax=rmax_f * ax.r, cen=cen)
    R = cp.R
    Rfit, okrow = robust_rows(R, cp.rref, ppm)
    acc = np.isfinite(R) & (R <= Rfit + delta)
    cov = acc.mean(1)                                  # row v = (t1 - t) * ppm
    tr = t_hi - (np.arange(len(cov)) + 0.5) / ppm
    # grow the accepted rows from the row of `grow_from` (t) while the cover stays
    i0 = int(np.clip(round((t_hi - grow_from) * ppm), 0, len(cov) - 1))
    good = ndi.uniform_filter1d(cov, max(1, int(0.5 * ppm))) > cover_min
    i_top = i0
    while i_top > 0 and good[i_top - 1]:
        i_top -= 1
    i_bot = i0
    while i_bot < len(cov) - 1 and good[i_bot + 1]:
        i_bot += 1
    ta, tb = float(tr[i_bot]), float(tr[i_top])
    if cover_min <= 0:                                 # no row stop: the tube terms alone decide the extent
        ta, tb = t_lo, t_hi
    # keep only the accepted pieces (theta wraps) that reach the anchor's rows: a cape / shoulder patch that is
    # accepted but cut off from the arm by a rejected ridge (the cape's edge cord) stays out
    lab, nl = ndi.label(acc, structure=np.ones((3, 3)))
    if nl:
        par = np.arange(nl + 1)
        def find(x):
            while par[x] != x:
                par[x] = par[par[x]]; x = par[x]
            return x
        for a_, b_ in zip(lab[:, 0], lab[:, -1]):
            if a_ and b_:
                ra, rb = find(a_), find(b_)
                if ra != rb:
                    par[ra] = rb
        root = np.array([find(x) for x in range(nl + 1)])
        lab = root[lab]
        band = slice(max(0, i0 - int(0.5 * ppm)), i0 + int(0.5 * ppm) + 1)
        ids_, cnt = np.unique(lab[band][lab[band] > 0], return_counts=True)
        keep = np.isin(lab, ids_[cnt >= 0.1 * cnt.sum()]) if len(ids_) else acc
    else:
        keep = acc
    if open_mm > 0:                                    # thin tips (the wedge between cape and bodice) would be strands
        k_ = int(round(open_mm * ppm)); se_ = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k_ + 1, 2 * k_ + 1))
        Pk = np.concatenate([keep[:, -64:], keep, keep[:, :64]], 1).astype(np.uint8)
        keep = cv2.morphologyEx(Pk, cv2.MORPH_OPEN, se_)[:, 64:-64] > 0
    P_ = np.concatenate([keep[:, -64:], keep, keep[:, :64]], 1)
    dk = (ndi.distance_transform_edt(~P_) - ndi.distance_transform_edt(P_))[:, 64:-64] / ppm
    Rhit = ndi.minimum_filter(np.where(np.isfinite(R), R, 1e9), 3)
    t, th, r = ax.coords(V)
    u = np.mod(th, 2 * np.pi) * cp.rref * ppm; v = (t_hi - t) * ppm
    pad = 4
    def samp(img):
        P = np.concatenate([img[:, -pad:], img, img[:, :pad]], 1)
        return ndi.map_coordinates(P, [np.clip(v, 0, img.shape[0] - 1), u + pad], order=1, mode="nearest")
    rf = samp(np.nan_to_num(Rfit, nan=-1e9)); rh = samp(Rhit)
    s = np.maximum(r - rf - delta, r - rh - tol)
    s = np.maximum(s, np.maximum(ta - t, t - tb))
    s = np.maximum(s, samp(dk) - 0.05)
    s[r > rmax_f * ax.r + 1.0] = np.inf                 # far from this tube: not evaluated
    if dbg is not None:
        lo, hi = np.nanpercentile(R, 2), np.nanpercentile(R, 98)
        vis = cv2.cvtColor(np.nan_to_num(np.clip((R - lo) / (hi - lo + 1e-9) * 255, 0, 255)).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        e = acc & ~ndi.binary_erosion(acc); vis[e] = (0, 0, 255)
        vis[acc & ~keep] = (vis[acc & ~keep] * 0.5 + np.array([0, 0, 128])).astype(np.uint8)
        for i in (i_top, i_bot):
            vis[i, :] = (0, 200, 0)
        dbg["img"] = vis; dbg["cp"] = cp
    return s, (ta, tb), dict(rows=len(cov), t_range=[round(ta, 2), round(tb, 2)], cover_med=round(float(np.median(cov[i_top:i_bot + 1])), 2))


def shape_diameter(V, F, idx, N, cen, n_cone=8, ang=25):
    import embreex.rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    sc = rtcs.EmbreeScene(); TriangleMesh(sc, V.astype(np.float32)[F])
    n = -N[idx]; o = cen[idx] + n * 1e-3
    e1 = np.cross(n, [0, 0, 1.0]); bad = np.linalg.norm(e1, axis=1) < 1e-3
    e1[bad] = np.cross(n[bad], [1.0, 0, 0]); e1 /= np.linalg.norm(e1, axis=1, keepdims=True); e2 = np.cross(n, e1)
    ca, sa = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    D = []
    for dr in [n] + [ca * n + sa * (np.cos(a) * e1 + np.sin(a) * e2) for a in np.linspace(0, 2 * np.pi, n_cone, endpoint=False)]:
        res = sc.run(o.astype(np.float32), dr.astype(np.float32), output=1)
        D.append(np.where(res["geomID"] >= 0, res["tfar"], np.inf))
    return np.median(np.array(D), 0)


def hand_field(d, cen, N, A, bang, feat, log):
    """per-vertex field (< 0 = hand) and the hand faces."""
    V, F = d["v"], d["f"]
    ax, t0, r_stack, walls, binfo, P = bang
    w = walls[0]                                       # the hand-side wall (low t)
    e = (cen - ax.a) @ w["u"] - w["off"]               # > 0 beyond the wall (hand side)
    tw = P[0, 0]
    c_w = ax.a + (w["off"] / (w["u"] @ ax.d)) * ax.d     # the axis point on the wall plane
    Rh = feat.get("hand_r", 9.0)
    near = (np.linalg.norm(cen - c_w, axis=1) < Rh) & ~d["cap"]
    idx = np.flatnonzero(near & (e > -0.5))
    sd = shape_diameter(V, F, idx, N, cen)
    SD = np.full(len(F), np.inf); SD[idx] = sd
    smax = feat.get("sdf_max", 7.0)
    thin = np.isfinite(SD) & (SD < smax)
    # seed: wrist faces just past the wall, near the axis
    t, th, r = ax.coords(cen)
    seed = thin & (e > 0) & (e < 0.8) & (r < r_stack + 0.3)
    comp, n = r6.components(F, thin)
    ks = np.unique(comp[seed]); ks = ks[ks >= 0]
    if not len(ks):
        return None, None, dict(error="no wrist seed")
    ar = np.bincount(comp[thin], A[thin], n)
    k = ks[np.argmax(ar[ks])]
    hand = comp == k
    # vertex field: mean shape diameter of the hand's faces round each vertex (others: +inf)
    num = np.zeros(len(V)); den = np.zeros(len(V))
    fi = np.flatnonzero(near & (e > -0.5) & np.isfinite(SD))
    for j in range(3):
        np.add.at(num, F[fi, j], np.minimum(SD[fi], 30) * A[fi]); np.add.at(den, F[fi, j], A[fi])
    sv = np.where(den > 0, num / np.maximum(den, 1e-12), np.inf) - smax
    inhand = np.zeros(len(V), bool); inhand[F[hand].ravel()] = True
    # vertices one ring outside the hand piece keep their value (so the cut lies between); the rest are outside
    ring = np.zeros(len(V), bool); ring[F[np.isin(F, np.flatnonzero(inhand)).any(1)].ravel()] = True
    sv[~ring] = np.inf
    ev = (V - ax.a) @ w["u"] - w["off"]
    sv = np.maximum(sv, -0.5 - ev)
    info = dict(hand_mm2=round(float(A[hand].sum()), 2), sdf_faces=int(len(idx)), seed_faces=int(seed.sum()))
    return sv, hand, info


def run(d, feat, log=print):
    V, F = d["v"], d["f"]; cen = V[F].mean(1); N, A = r6.normals(V, F)
    cap = d["cap"]
    ppm = feat.get("ppm", 20.0); delta = feat.get("delta", 0.25); tol = feat.get("tol", 0.15)
    info = {}
    segs = [np.asarray(p, float) for p in feat["segments"]]
    axes = []
    for p in segs:
        a, dd, rr, inf = revaxis.fit_limb(cen, N, A, p, ~cap, log=None)
        axes.append(cyl.Axis(a, dd, rr)); info.setdefault("axes", []).append(dict(a=a.round(3).tolist(), d=dd.round(4).tolist(), r=round(rr, 3), inliers=inf["inliers"]))
    bang = None
    if feat.get("bangles_at") is not None:
        bang = sp_bangle.detect(d, feat["bangles_at"], log)
        info["bangles"] = bang[4]
    # elbow between consecutive segments: closest approach of the axes
    S = np.full(len(V), np.inf)
    dbgs = []
    for i, (ax, p) in enumerate(zip(axes, segs)):
        tp = float((p - ax.a) @ ax.d)
        lo, hi = tp - feat.get("reach", 12.0), tp + feat.get("reach", 12.0)
        for j in (i - 1, i + 1):
            if 0 <= j < len(axes):
                o = axes[j]
                w0 = ax.a - o.a; b = ax.d @ o.d; dd_ = ax.d @ w0; e_ = o.d @ w0
                den = 1 - b * b
                ti = (b * e_ - dd_) / den if den > 1e-6 else tp
                ov = feat.get("overlap", 2.0)
                if (segs[j] - ax.a) @ ax.d > tp:
                    hi = min(hi, ti + ov)
                else:
                    lo = max(lo, ti - ov)
        if bang is not None and i == 0:
            bax = bang[0]; wh = bang[3][1]
            # the forearm starts at the stack's arm-side wall (0.5 mm into the stack: the bangles feature repaints it)
            tw = float((bax.a + (wh["off"] / (wh["u"] @ bax.d)) * bax.d - ax.a) @ ax.d)
            lo = max(lo, min(tw, tp) - 1.0)
        dbg = {} if feat.get("dbg") else None
        s, trng, tinf = tube(V, F, cen, ax, lo, hi, ppm, delta, tol, feat.get("cover_min", [0.3] * len(segs))[i], tp, log, dbg,
                               open_mm=feat.get("open_mm", 0.3))
        if bang is not None and i == 0:
            bax = bang[0]; wh = bang[3][1]
            ev = (V - bax.a) @ wh["u"] - wh["off"]
            s = np.maximum(s, -0.5 - ev)
        tinf["span"] = [round(lo, 2), round(hi, 2)]
        info[f"seg{i}"] = tinf
        S = np.minimum(S, s)
        if dbg:
            dbgs.append(dbg["img"])
    hand = None
    if bang is not None and feat.get("hand", True):
        sh, hand, hinf = hand_field(d, cen, N, A, bang, feat, log)
        info["hand"] = hinf
        if sh is not None:
            S = np.minimum(S, sh)
    frm = [NAMES.get(x, x) for x in feat.get("from", ["gold"])]
    cand = np.isin(d["l"], frm) & ~cap & ~d["protect"] & np.isfinite(S[F]).any(1)
    if feat.get("dbg") and dbgs:
        Wm = max(im.shape[1] for im in dbgs)
        cv2.imwrite(feat["dbg"], np.concatenate([np.pad(im, ((0, 4), (0, Wm - im.shape[1]), (0, 0))) for im in dbgs], 0))
    d, pinf, inside = field.paint(d, S, cand, r6.SKIN, None, log=log)
    info.update(pinf)
    # specks: small gold / skin pieces left in the arm region
    V, F, L = d["v"], d["f"], d["l"]
    cen2 = V[F].mean(1)
    reg = np.zeros(len(F), bool)
    for ax, p in zip(axes, segs):
        t, th, r = ax.coords(cen2); reg |= (r < 2.0 * ax.r) & (np.linalg.norm(cen2 - p, axis=1) < feat.get("reach", 12.0) + 3)
    L2 = r6.clean_specks(V, F, L, reg, [r6.SKIN, r6.GOLD], feat.get("speck_mm2", 0.3), keep=d["protect"] | d["cap"], log=log)
    info["speck_faces"] = int((L2 != L).sum()); d = dict(d); d["l"] = L2
    log(f"    limb {feat['id']}: {info}")
    return d, info
