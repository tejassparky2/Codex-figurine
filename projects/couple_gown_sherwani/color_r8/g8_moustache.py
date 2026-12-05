"""r8 G6: the groom's moustache, DESIGNED (owner r8 circle G6: "thin, uneven and jagged"; art: a clean even band from
mouth corner to mouth corner, joined to the beard at the corners, smooth top and bottom edges; lips stay skin, RULES 4.3).

In a mouth frame (camera along the face normal at the mouth, 60 px/mm):
  lens   = the skin of the lips (the skin piece at the mouth centre, closed by the beard / moustache black);
  bottom = the lens top (the r4 designed upper-lip line), smoothed along x (Gaussian, sig_b mm);
  top    = bottom - T mm (even band), never above the nose base (crease search just under the nose) + clear mm,
           smoothed along x (Gaussian, sig_t mm) so the philtrum dip is a soft curve;
  ends   = the band runs between the lens ends (the mouth corners) minus `end` mm; outside, the old black (the corner
           strips that join the beard) stays; the union is blurred (sig_u mm) so the joins are round.
Inside the ROI (between the corners, above the lip line, below the nose) faces become black inside the band and skin
outside it; a conforming cut along the outline (hmap.Proj.apply).  Lips, beard below the mouth, eyes: untouched.
design(sub) -> mask info; run(sub, log) -> sub2"""
import numpy as np, cv2
from scipy import ndimage as ndi
import r6, hmap, relief

C = np.array([27.0, -18.0, 94.5])
LIPS = np.array([27.0, -18.5, 92.8])          # a point on the lips (inside the lens)
N = np.array([0.008, -0.997, -0.082])
PPM, HALF = 60, 9.5
SKIN, BLACK = r6.SKIN, r6.BLACK


def make_map(sub):
    V, F = sub["v"], sub["f"]
    cen = V[F].mean(1)
    sel = r6.ball(V, F, C, 1.5 * HALF + 2, cen)
    pr = hmap.Proj(V, F, C, N / np.linalg.norm(N), [0, 0, 1], HALF, PPM, sel)
    return pr


def hvalleys(H, ppm, sc=0.08, thr=2.0, cos_min=0.82, min_len=0.8):
    """valley lines that run within ~35 deg of horizontal (Hessian at sc mm), thinned along y, chains wider than
    min_len mm only (the nose base, the slab top; the diagonal hair grooves are dropped)"""
    Hf = relief.fill_nan(H)
    sm = ndi.gaussian_filter(Hf, sc * ppm)
    Hy, Hx = np.gradient(sm, 1.0 / ppm)
    Hyy, _ = np.gradient(Hy, 1.0 / ppm); Hxy, Hxx = np.gradient(Hx, 1.0 / ppm)
    tr = Hxx + Hyy; det = Hxx * Hyy - Hxy ** 2
    l1 = tr / 2 + np.sqrt(np.maximum(tr ** 2 / 4 - det, 0))
    vx = Hxy; vy = l1 - Hxx
    across_y = np.abs(vy) / (np.hypot(vx, vy) + 1e-12)
    line = (l1 > thr) & (across_y > cos_min) & (l1 >= ndi.maximum_filter1d(l1, int(0.12 * ppm) | 1, axis=0))
    lb, n = ndi.label(ndi.binary_dilation(line, iterations=2))
    keep = np.zeros(n + 1, bool)
    for i, sl in enumerate(ndi.find_objects(lb)):
        if sl is not None and (sl[1].stop - sl[1].start) / ppm > min_len:
            keep[i + 1] = True
    return line & keep[lb], Hf


def design(pr, L, T_mid=1.45, T_end=1.0, ramp=2.2, gap_min=0.35, h_nose=0.8, sig_b=0.6, sig_t=0.45, end=0.35,
           sig_u=0.08, dbg=None, log=print):
    """band: bottom = lens top (smoothed); top = designed thickness T(s) (T_end at the mouth corners rising over
    `ramp` mm to T_mid), but where the NOSE base crease (a horizontal valley with the surface rising > h_nose mm
    0.4 mm above it) is less than gap_min mm above that top, the top is the crease itself (art: the moustache hugs
    the nose base; no skin sliver under the nostrils); never above the nose crease."""
    ok = pr.ids >= 0
    lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
    W = pr.W; ppm = PPM
    cx, cy, _ = pr.pix(LIPS[None])
    sk = lab == SKIN
    lb, n = ndi.label(sk)
    k = lb[int(cy[0]), int(cx[0])]
    if k == 0:
        raise RuntimeError("moustache: mouth centre is not skin")
    lens = lb == k
    area = lens.sum() / ppm ** 2
    if not (10 < area < 60):
        raise RuntimeError(f"moustache: lens area {area:.1f} mm2 (lips not closed by black?)")
    ys, xs = np.nonzero(lens)
    x0, x1 = xs.min(), xs.max()
    cols = np.arange(x0, x1 + 1)
    top = np.array([np.flatnonzero(lens[:, x]).min() if lens[:, x].any() else -1 for x in cols], float)
    good = top >= 0
    e = int(end * ppm)
    inner = (cols >= x0 + e) & (cols <= x1 - e) & good
    xi = cols[inner]; bi = top[inner]
    bs = ndi.gaussian_filter1d(bi, sig_b * ppm, mode="nearest")
    # designed thickness profile
    dist = np.minimum(xi - xi[0], xi[-1] - xi) / ppm
    u = np.clip(dist / ramp, 0, 1); u = u * u * (3 - 2 * u)
    T = T_end + (T_mid - T_end) * u
    td = bs - T * ppm
    # nose base crease per column
    chain, Hf = hvalleys(pr.H, ppm)
    nb = np.full(len(xi), np.nan)
    up = int(0.4 * ppm)
    for j, x in enumerate(xi):
        y_lo = int(bs[j] - 2.4 * ppm); y_hi = int(bs[j] - 0.5 * ppm)
        if y_lo - up < 0:
            continue
        cand = np.flatnonzero(chain[y_lo:y_hi, x]) + y_lo
        for y in cand[::-1]:                                   # lowest first (closest to the lip)
            if Hf[y - up, x] - Hf[y, x] > h_nose:
                nb[j] = y
                break
    has = np.isfinite(nb)
    snap = has & (td - nb < gap_min * ppm)
    tp = np.where(snap, nb, td)
    ts = ndi.gaussian_filter1d(tp, sig_t * ppm, mode="nearest")
    ts = np.where(has, np.maximum(ts, nb), ts)                 # never above the nose crease
    ts = np.minimum(ts, bs - 0.45 * ppm)                       # never thinner than 0.45 mm (printable)
    band = np.zeros((W, W), bool)
    yy = np.arange(W)[:, None]
    band[:, xi] = (yy >= ts[None, :]) & (yy <= bs[None, :] + 0.5)
    roi = np.zeros((W, W), bool)
    roi[:, xi] = (yy >= ts[None, :] - 0.9 * ppm) & (yy <= bs[None, :] + 1)
    roi &= ~lens
    old_blk = lab == BLACK
    keep_old = old_blk & ~roi
    M = band | keep_old
    M = ndi.gaussian_filter(M.astype(np.float32), sig_u * ppm) > 0.5
    M &= ~(lens & ~band)
    th = (bs - ts) / ppm
    mid = np.interp(np.arange(W), xi, (bs + ts) / 2)          # band centre line (extended flat past the corners)
    upper = np.arange(W)[:, None] < mid[None, :]
    info = dict(lens_mm2=round(float(area), 2), cols=int(len(xi)), T_mid=T_mid, T_end=T_end,
                thick_min=round(float(th.min()), 3), thick_med=round(float(np.median(th)), 3),
                thick_max=round(float(th.max()), 3), nose_cols=int(has.sum()), snap_cols=int(snap.sum()),
                bottom_shift_max=round(float(np.abs(bs - bi).max() / ppm), 3))
    log(f"    moustache design: {info}")
    if dbg:
        pal = {0: (168, 186, 230), 1: (16, 14, 14), 2: (255, 255, 255), 3: (51, 204, 255), 4: (131, 76, 133), -1: (240, 240, 240)}
        img = np.zeros((W, W, 3), np.uint8)
        for kk, c in pal.items():
            img[lab == kk] = c
        gy, gx = np.gradient(ndi.gaussian_filter(Hf, 0.6), 1.0 / ppm)
        sh = np.clip((0.5 * gx + 0.5 * gy + 0.7) / np.sqrt(gx ** 2 + gy ** 2 + 1) / np.sqrt(.99), 0, 1)
        g = cv2.cvtColor((sh * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        g2 = g.copy()
        g[chain] = (255, 0, 255)
        for im in (img, g, g2):
            hmap.contour(im, M, (0, 200, 0)); hmap.contour(im, roi, (255, 120, 0))
        hmap.contour(g, old_blk, (0, 220, 255))
        for j in range(0, len(xi), 3):
            if has[j]:
                cv2.circle(g, (int(xi[j]), int(nb[j])), 1, (0, 0, 255) if snap[j] else (255, 0, 0), -1)
        new = img.copy(); new[M & ok] = (16, 14, 14); new[(~M) & roi & ok & (lab == BLACK)] = (168, 186, 230)
        cv2.imwrite(dbg, np.concatenate([np.concatenate([img, new], 1), np.concatenate([g, g2], 1)], 0))
    info["upper"] = upper
    return M, roi, info


def zone_faces(pr, V, F, img_mask, deep=1.2):
    """faces whose centroid projects into img_mask and lies within `deep` mm behind the visible surface (seen or not)"""
    Cc = V[F].mean(1)
    px, py, z = pr.pix(Cc)
    inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
    out = np.zeros(len(F), bool)
    j = np.flatnonzero(inb)
    ix = np.round(px[j]).astype(int); iy = np.round(py[j]).astype(int)
    m = img_mask[iy, ix] & (z[j] <= Dmin[iy, ix] + deep)
    out[j[m]] = True
    vis = np.zeros(len(F), bool); vis[np.unique(pr.ids[img_mask & (pr.ids >= 0)])] = True
    return out | vis


def label_unseen(pr, V, F, L, rest, sdf, lab_in, lab_out, deep=1.2, shallow=0.3):
    """faces the map does not see.  SHALLOW ones (centroid <= `shallow` mm behind the surface seen at its pixel: the
    walls of the hair grooves) are labelled by the sdf at their pixel.  DEEP ones (under an overhang: the nostrils
    hang over the moustache top) never become lab_in; they lose lab_in only where their pixel is outside the design.
    L is changed in place; returns (n_shallow, n_deep)."""
    if not len(rest):
        return 0, 0
    Cc = V[F[rest]].mean(1)
    px, py, z = pr.pix(Cc)
    inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    D0 = np.where(np.isnan(pr.D), 1e9, pr.D)
    Dmin = ndi.minimum_filter(D0, 5)
    Dm = np.full(len(rest), 1e9); Dp = np.full(len(rest), 1e9)
    Dm[inb] = ndi.map_coordinates(Dmin, [py[inb], px[inb]], order=0)
    Dp[inb] = ndi.map_coordinates(ndi.maximum_filter(D0, 3), [py[inb], px[inb]], order=0)
    near = inb & (z <= Dm + deep)
    sh = near & (z <= Dp + shallow)
    dp = near & ~sh
    sv = np.full(len(rest), np.nan)
    sv[near] = ndi.map_coordinates(sdf, [py[near], px[near]], order=1, mode="nearest")
    L[rest[sh & (sv < 0)]] = lab_in
    L[rest[sh & (sv >= 0)]] = lab_out
    f = rest[dp & (sv >= 0)]
    L[f[L[f] == lab_in]] = lab_out
    return int(sh.sum()), int(dp.sum())


def run(sub, log=print, dbg=None, down_cos=0.5, speck=0.1, hole_mm=0.5, **kw):
    pr = make_map(sub)
    L = sub["l"]
    M, roi, info = design(pr, L, dbg=dbg, log=log, **kw)
    upper = info.pop("upper")
    V, F = sub["v"], sub["f"]
    roi_d = ndi.binary_dilation(roi, iterations=int(0.15 * PPM)) & (pr.ids >= 0)
    zone = zone_faces(pr, V, F, roi_d)
    may = zone & np.isin(L, [SKIN, BLACK]) & ~sub["cap"] & ~sub["protect"]
    # the nostril / columella underside seen at a grazing angle near the crease: the camera smears the band onto it
    # (black blobs under the nose from the side, r8 run e).  Faces facing down and away from the camera keep their label.
    fn, _ = r6.normals(V, F)
    down = (fn @ (N / np.linalg.norm(N)) < down_cos) & (fn[:, 2] < -0.3)
    # faces in a hole (the nostrils: the camera looks slightly up into them): the surface 0..0.5 mm BELOW in the map
    # (towards the lip) stands > hole_mm higher.  They keep their label (r8 run g: black islands inside the nostrils).
    Hf = relief.fill_nan(pr.H)
    k = int(0.5 * PPM)
    hb = ndi.maximum_filter(Hf, size=(2 * k + 1, 1), origin=(-k, 0))
    hole_img = (hb - Hf) > hole_mm
    Cc = V[F].mean(1); px, py, _ = pr.pix(Cc)
    inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    hole = np.zeros(len(F), bool); up_f = np.zeros(len(F), bool)
    iy, ix = np.round(py[inb]).astype(int), np.round(px[inb]).astype(int)
    hole[inb] = hole_img[iy, ix]; up_f[inb] = upper[iy, ix]
    # only ABOVE the band centre (nostrils); below it the slab underside and the lip line are the band's own edge
    down &= up_f; hole &= up_f
    info_may = dict(down_kept=int((may & down).sum()), hole_kept=int((may & hole & ~down).sum()))
    may &= ~down & ~hole
    sdf = hmap.sdf_of(M, PPM, 0.8)
    V2, F2, arrs, inside, valid = pr.apply(V, F, sdf, [L, sub["cap"], sub["src"], sub["protect"], may], may)
    L2, cap2, src2, prot2, may2 = arrs
    old = L2.copy(); L2 = L2.copy()
    L2[valid & inside & may2] = BLACK
    L2[valid & ~inside & may2] = SKIN
    n_sh, n_dp = label_unseen(pr, V2, F2, L2, np.flatnonzero(may2 & ~valid), sdf, BLACK, SKIN)
    info.update(info_may)
    info["unseen_shallow"] = n_sh; info["unseen_deep"] = n_dp
    _, ar = r6.normals(V2, F2)
    info.update(to_black_mm2=round(float(ar[(old == SKIN) & (L2 == BLACK)].sum()), 3),
                to_skin_mm2=round(float(ar[(old == BLACK) & (L2 == SKIN)].sum()), 3), faces_added=len(F2) - len(F))
    log(f"    moustache cut: +{info['faces_added']} faces, {info['to_black_mm2']} mm2 -> black, {info['to_skin_mm2']} mm2 -> skin")
    s2 = dict(sub); s2.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    # crumbs the cut left (pieces < 0.05 mm2 of black / skin in the zone)
    cen = V2[F2].mean(1)
    reg = r6.ball(V2, F2, C, 6.5, cen)          # whole mouth area: old black stranded by the cut (nostril insides) too
    s2["l"] = r6.clean_specks(V2, F2, s2["l"], reg, [SKIN, BLACK], speck, keep=s2["cap"] | s2["protect"], log=log)
    return s2, info
