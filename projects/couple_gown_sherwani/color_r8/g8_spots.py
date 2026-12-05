"""r8 spot fixes (owner circles 2026-12-05 night, circles_r8/*).  Each function takes a crop dict and returns (crop, info).
Model-specific on purpose (owner 2026-12-04: any session may write model-specific code when it helps)."""
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import r6, hmap, relief

SKIN, BLACK, WHITE, GOLD = r6.SKIN, r6.BLACK, r6.WHITE, r6.GOLD


def yaw_n(yaw):
    a = np.radians(yaw); n = -np.array([np.sin(a), np.cos(a), 0.0]); return n


def labmap(pr, L):
    ok = pr.ids >= 0
    return np.where(ok, L[np.maximum(pr.ids, 0)], -1), ok


def design_prot(sub, grow=1.5):
    from s7 import design_prot as dp
    return dp(sub, grow)


# ------------------------------------------------------------------ G4: his left ear front (G4_C: used by g4w)
G4_C = np.array([42.3, -5.65, 101.5])


# (the first G4 attempt, a "rope" watershed from yaw 20, put black spikes on the ear: removed; see g4 below)


# ------------------------------------------------------------------ shared: cut along a mask, add one label
def paint_add(sub, pr, M, lab_in, from_labels, may, deep=0.3, shallow=0.25, log=print):
    """conforming cut along M's outline (hmap.Proj.apply) and faces inside M of from_labels -> lab_in.  Only ADDS lab_in
    (nothing outside changes).  Faces the map does not see: within `shallow` mm behind the surface seen at their pixel
    they follow the mask; deeper ones are left alone.  Returns (sub2, added_mm2, faces_added)."""
    V, F, L = sub["v"], sub["f"], sub["l"]
    ok = pr.ids >= 0
    zone_img = ndi.binary_dilation(M, iterations=3) & ok
    Cc = V[F].mean(1); px, py, z = pr.pix(Cc)
    inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    D0 = np.where(np.isnan(pr.D), 1e9, pr.D)
    Dmax = ndi.maximum_filter(D0, 3)
    zf = np.zeros(len(F), bool)
    iy, ix = np.round(py[inb]).astype(int), np.round(px[inb]).astype(int)
    zf[np.flatnonzero(inb)[zone_img[iy, ix] & (z[inb] <= Dmax[iy, ix] + shallow)]] = True
    vis = np.zeros(len(F), bool); vis[np.unique(pr.ids[zone_img])] = True
    allow = (zf | vis) & may & np.isin(L, from_labels)
    sdf = hmap.sdf_of(M, pr.ppm, 0.8)
    V2, F2, arrs, inside, valid = pr.apply(V, F, sdf, [L, sub["cap"], sub["src"], sub["protect"], allow], allow)
    L2, cap2, src2, prot2, al2 = arrs
    L2 = L2.copy(); old = L2.copy()
    L2[valid & inside & al2] = lab_in
    rest = np.flatnonzero(al2 & ~valid)
    if len(rest):
        px, py, z = pr.pix(V2[F2[rest]].mean(1))
        inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
        Dp = np.full(len(rest), 1e9); Dp[inb] = ndi.map_coordinates(Dmax, [py[inb], px[inb]], order=0)
        sv = np.full(len(rest), np.inf); sv[inb] = ndi.map_coordinates(sdf, [py[inb], px[inb]], order=1, mode="nearest")
        L2[rest[(z <= Dp + shallow) & (sv < 0)]] = lab_in
    _, ar = r6.normals(V2, F2)
    added = float(ar[(old != lab_in) & (L2 == lab_in)].sum())
    s2 = dict(sub); s2.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    return s2, added, len(F2) - len(F)


# ------------------------------------------------------------------ G5 / G4: the sideburn's textured rim
def sideburn_rim(sub, C, R=3.5, n=None, half=4.5, ppm=60, t_rim=0.008, t_low=0.003, far=0.3, smooth=0.35, name="rim",
                 blend=1.2, blend_at=None, blend_r=2.5, smooth_r=None, log=print):
    """owner G5 (his right cheek) / G4 (his left ear front): "thin black line"; art: the sideburn joins the beard as a
    solid shape.  The sculpted sideburn / beard band is hair texture up to a raised rim on the cheek side; r7's black
    stopped up to 0.8 mm short of the rim, so from the hero side its front shows as skin and the hair reads as a thin
    line.  In the band's own frame (normal = mean of the black faces near C): texture energy E = |H - G(H, 0.05)|
    blurred 0.15 mm; the rim = E > t_rim within 1 mm of the black.  Watershed on the crease map, markers: black + rim
    inside, smooth skin (> far mm from any E > t_low) outside -> the boundary lands on the rim's outer foot (the sculpt
    edge).  Inside a disk of R mm round C, black is ADDED up to that edge (nothing turns skin)."""
    C = np.asarray(C, float)
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    if n is None:
        nb = r6.ball(V, F, C, 2.0, cen) & (L == BLACK)
        n = relief.frame_normal(V, F, nb)
    n = np.asarray(n, float); n /= np.linalg.norm(n)
    sel = r6.ball(V, F, C, 1.5 * half + 1.5, cen)
    pr = hmap.Proj(V, F, C, n, [0, 0, 1], half, ppm, sel)
    lab, ok = labmap(pr, L); W = pr.W
    Hf = relief.fill_nan(pr.H)
    E = ndi.gaussian_filter(np.abs(Hf - ndi.gaussian_filter(Hf, 0.05 * ppm)), 0.15 * ppm); E[~ok] = 0
    blk = ok & (lab == BLACK)
    dB = ndi.distance_transform_edt(~blk) / ppm
    rim = (E > t_rim) & (dB < 1.0) & ok
    farm = ndi.distance_transform_edt(~(E > t_low)) / ppm > far
    cr = hmap.crease(pr.H, ppm, 0.04); crb = cv2.GaussianBlur(np.clip(cr, 0, 20), (0, 0), 1.0)
    mk = np.zeros((W, W), np.int32)
    mk[(ok & (lab != BLACK) & farm) | ~ok] = 1
    mk[blk | rim] = 2
    WS = (watershed(crb, mk) == 2) & ok
    WS = ndi.binary_opening(WS, iterations=max(1, int(0.08 * ppm)))
    WS = ndi.gaussian_filter(WS.astype(np.float32), 0.06 * ppm) > 0.5
    yy, xx = np.mgrid[:W, :W]
    rr = np.hypot(xx - W / 2, yy - W / 2) / ppm
    if blend:
        # r8 fix: a hard disk left a 0.2-0.5 mm step where the new edge met the old one at the disk rim (fixture
        # r7-groom-3 wiggle 0.047 -> 0.186 rad/mm).  Blend the two signed distances over `blend` mm inside the rim.
        # Only near blend_at (when given): a soft rim everywhere left a narrow skin finger at the sideburn top.
        w = np.clip((R - rr) / blend, 0.0, 1.0); w = w * w * (3 - 2 * w)
        if blend_at is not None:
            jx, jy, _ = pr.pix(np.asarray(blend_at, float)[None])
            b = np.clip(1.0 - np.hypot(xx - jx[0], yy - jy[0]) / ppm / blend_r, 0.0, 1.0); b = b * b * (3 - 2 * b)
            w = b * w + (1 - b) * (rr < R)
        s = w * hmap.sdf_of(WS, ppm, 1.0) + (1 - w) * hmap.sdf_of(blk, ppm, 1.0)
        M = ndi.binary_fill_holes((s < 0) | blk) & ok
    else:
        M = ndi.binary_fill_holes((WS & (rr < R)) | blk) & ok
    new_map = float((M & ~blk).sum() / ppm ** 2)
    may = r6.ball(V, F, C, R + 1.0, cen) & ~sub["cap"] & ~design_prot(sub)
    s2, added, nf = paint_add(sub, pr, M, BLACK, [SKIN], may, log=log)
    if smooth:
        import csmooth
        c2 = s2["v"][s2["f"]].mean(1)
        reg = np.linalg.norm(c2 - C, axis=1) < (R + 0.3 if smooth_r is None else smooth_r)
        s2, _ = csmooth.smooth_line(s2, reg, BLACK, SKIN, sigma=smooth, select=lambda ch: ch["length"] > 1.5,
                                    name=name + " smooth", fixed=design_prot(s2), artefact=1.0, log=log)
    info = dict(normal=np.round(n, 3).tolist(), new_mm2_map=round(new_map, 3), black_added_mm2=round(added, 3), faces_added=nf)
    log(f"    {name}: n {info['normal']}, map {new_map:.2f} mm2, black +{added:.3f} mm2, +{nf} faces")
    return s2, info


G5_C = np.array([15.684, -5.135, 96.003])


G5_J = np.array([16.717, -7.612, 93.155])     # where the new rim edge rejoins the r7 beard edge (fixture r7-groom-3)


def g5(sub, log=print, j_sigma=0.6, j_r=2.5, **kw):
    """sideburn rim (blend 1.2 mm at the disk rim), then the join with the r7 beard edge smoothed on its own
    (sigma j_sigma in a ball of j_r mm round G5_J).  Smoothing the whole chain out to 5.5 mm instead cut across the
    raised rim at the sideburn top (skin ridge) and left black spikes on the far edge: rejected."""
    kw.setdefault("blend_at", G5_J)
    s2, info = sideburn_rim(sub, G5_C, name="g5 sideburn rim", log=log, **kw)
    if j_sigma:
        import csmooth
        c2 = s2["v"][s2["f"]].mean(1)
        reg = np.linalg.norm(c2 - G5_J, axis=1) < j_r
        s2, _ = csmooth.smooth_line(s2, reg, BLACK, SKIN, sigma=j_sigma, select=lambda ch: ch["length"] > 1.5,
                                    name="g5 join smooth", fixed=design_prot(s2), artefact=1.0, log=log)
    return s2, info


def g4w(sub, log=print, **kw):
    return sideburn_rim(sub, G4_C, name="g4 sideburn rim", log=log, **kw)


# ------------------------------------------------------------------ G4: the notch in his left sideburn's front edge
G4N_C = np.array([40.19, -10.28, 101.6])     # centroid of the skin notch faces (r7), normal ~ yaw -33


def g4(sub, log=print, yaw=-33, half=2.5, ppm=80, close_mm=0.6, R=1.6, xmax=41.0, smooth=0.3):
    """owner G4 "thin black line" in front of his left ear.  From the hero side the sideburn hides behind the cheek;
    what shows is its front edge strip next to the ear, black above and below with a ~1 mm skin gap.  That gap is a
    skin NOTCH in the sideburn's front edge (hair texture painted skin, 0.4 mm deep, seen face-on from yaw -15) plus
    the ear's tragus in front of it (geometry: stays skin).  The notch is filled up to the sculpted edge crease
    (watershed in a yaw -15 frame), only inside a disk of R mm and only in front of the ear (x < xmax), cut + csmooth."""
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    pr = hmap.Proj(V, F, G4N_C, yaw_n(yaw), [0, 0, 1], half, ppm, None)
    lab, ok = labmap(pr, L); W = pr.W
    blk = ok & (lab == BLACK)
    # the sideburn's sculpted front edge is a crease: watershed between the black (inside) and skin farther than
    # close_mm from it (outside) puts the boundary on that crease, which fills the notch
    cr = hmap.crease(pr.H, ppm, 0.04); crb = cv2.GaussianBlur(np.clip(cr, 0, 20), (0, 0), 1.0)
    dB = ndi.distance_transform_edt(~blk) / ppm
    mk = np.zeros((W, W), np.int32); mk[(ok & ~blk & (dB > close_mm)) | ~ok] = 1; mk[blk] = 2
    cl = (watershed(crb, mk) == 2) & ok
    yy, xx = np.mgrid[:W, :W]
    disk = np.hypot(xx - W / 2, yy - W / 2) < R * ppm
    Pm = np.where(ok[..., None], pr.P, np.nan)
    front = np.nan_to_num(Pm[..., 0], nan=1e9) < xmax
    M = blk | (cl & disk & front & ok)
    M = ndi.gaussian_filter(M.astype(np.float32), 0.05 * ppm) > 0.5
    M |= blk
    new_map = float((M & ~blk).sum() / ppm ** 2)
    may = r6.ball(V, F, G4N_C, R + 1.0, cen) & ~sub["cap"] & ~design_prot(sub) & (cen[:, 0] < xmax)
    s2, added, nf = paint_add(sub, pr, M, BLACK, [SKIN], may, log=log)
    if smooth:
        import csmooth
        c2 = s2["v"][s2["f"]].mean(1)
        reg = (np.linalg.norm(c2 - G4N_C, axis=1) < R + 0.8) & (c2[:, 0] < xmax)
        s2, _ = csmooth.smooth_line(s2, reg, BLACK, SKIN, sigma=smooth, select=lambda ch: ch["length"] > 0.8,
                                    name="g4 notch smooth", fixed=design_prot(s2), artefact=0.3, log=log)
    info = dict(new_mm2_map=round(new_map, 3), black_added_mm2=round(added, 3), faces_added=nf)
    log(f"    g4 notch: map {new_map:.3f} mm2, black +{added:.3f} mm2, +{nf} faces")
    return s2, info


# ------------------------------------------------------------------ shared: fill a black shape out to its sculpt crease
def crease_fill(sub, C, n, seed_pt=None, half=2.5, ppm=80, R=1.6, reach=0.6, scale=0.04, smooth=0.3, sm_r=None,
                lab_in=BLACK, name="crease fill", may_extra=None, eye=False, log=print, dbg=None):
    """the black shape (the component nearest seed_pt in the map, or all black) is grown to the sculpt crease round it:
    watershed on the crease map, markers: that black inside, everything farther than `reach` mm from it (and every
    other label / other black piece) outside.  Only inside a disk of R mm round C; cut + csmooth (sigma smooth)."""
    C = np.asarray(C, float)
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    n = np.asarray(n, float); n = n / np.linalg.norm(n)
    pr = hmap.Proj(V, F, C, n, [0, 0, 1], half, ppm, r6.ball(V, F, C, 1.5 * half + 1.5, cen))
    lab, ok = labmap(pr, L); W = pr.W
    blk = ok & (lab == lab_in)
    if seed_pt is not None:
        lb, k = ndi.label(blk)
        sx, sy, _ = pr.pix(np.asarray(seed_pt, float)[None])
        ys, xs = np.nonzero(blk)
        j = np.argmin((xs - sx[0]) ** 2 + (ys - sy[0]) ** 2)
        shape = lb == lb[ys[j], xs[j]]
    else:
        shape = blk
    cr = hmap.crease(pr.H, ppm, scale); crb = cv2.GaussianBlur(np.clip(cr, 0, 20), (0, 0), 1.0)
    dB = ndi.distance_transform_edt(~shape) / ppm
    yy, xx = np.mgrid[:W, :W]
    disk = np.hypot(xx - W / 2, yy - W / 2) < R * ppm
    mk = np.zeros((W, W), np.int32)
    mk[(ok & ~shape & ((dB > reach) | (lab != SKIN))) | ~ok | ~disk] = 1
    mk[shape] = 2
    G = (watershed(crb, mk) == 2) & ok
    G = ndi.gaussian_filter(G.astype(np.float32), 0.04 * ppm) > 0.5
    M = (G & disk & (lab == SKIN)) | blk
    new_map = float((M & ~blk).sum() / ppm ** 2)
    # eye spots (eye=True): protected SKIN may change (the r5u eye windows protect the lids); designed non-skin never
    fixed0 = (sub["protect"] & (L != SKIN)) if eye else design_prot(sub)
    may = r6.ball(V, F, C, R + 1.0, cen) & ~sub["cap"] & ~fixed0
    if may_extra is not None:
        may &= may_extra(sub)
    s2, added, nf = paint_add(sub, pr, M, lab_in, [SKIN], may, log=log)
    if eye:                                   # the new eye paint is design from now on
        s2 = dict(s2)
        near = np.linalg.norm(s2["v"][s2["f"]].mean(1) - C, axis=1) < R + 1.0
        if len(s2["protect"]) != len(s2["f"]):
            raise RuntimeError(f"protect {len(s2['protect'])} vs faces {len(s2['f'])}")
        s2["protect"] = s2["protect"] | ((s2["l"] == lab_in) & near)
    if smooth:
        import csmooth
        c2 = s2["v"][s2["f"]].mean(1)
        reg = np.linalg.norm(c2 - C, axis=1) < (sm_r or R + 0.8)
        if may_extra is not None:
            reg &= may_extra(s2)
        fx = (s2["protect"] & ~np.isin(s2["l"], [lab_in, SKIN])) if eye else design_prot(s2)
        s2, _ = csmooth.smooth_line(s2, reg, lab_in, SKIN, sigma=smooth, select=lambda ch: ch["length"] > 0.8,
                                    name=name + " smooth", fixed=fx, artefact=0.3, keep_prot=not eye, log=log)
    if dbg:
        g = hmap.vis(np.clip(crb, 0, 20), 0, 8)
        hmap.contour(g, blk, (0, 0, 255)); hmap.contour(g, M, (0, 255, 0)); hmap.contour(g, disk, (255, 0, 0))
        cv2.imwrite(dbg, g)
    info = dict(new_mm2_map=round(new_map, 3), added_mm2=round(added, 3), faces_added=nf)
    log(f"    {name}: map {new_map:.3f} mm2, +{added:.3f} mm2, +{nf} faces")
    return s2, info


# ------------------------------------------------------------------ G1: his right brow tail
G1_C = np.array([14.972, -10.631, 104.88])


def g1(sub, log=print, **kw):
    """owner G1 (his right eye, outer upper corner / brow tail): the black brow stops ~1.3 mm short of the sculpted
    brow tail, a blunt notch; the tail is a raised ridge with a crease outline: grow the brow out to it."""
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    n = relief.frame_normal(V, F, r6.ball(V, F, G1_C, 1.5, cen))
    kw.setdefault("reach", 1.6); kw.setdefault("R", 2.8); kw.setdefault("half", 3.5)   # R 2.0: a step on the lower edge
    return crease_fill(sub, G1_C, n, seed_pt=(15.6, -11.2, 105.4), name="g1 brow tail", log=log,
                       dbg="work/g1_dbg.jpg", **kw)


# ------------------------------------------------------------------ G2: his right eye, upper lash inner part
G2_C = np.array([20.9, -12.9, 103.4])


def g2(sub, log=print, **kw):
    """owner G2 (his right eye, inner part of the upper lash): the black lash tapers off ~1.5 mm before its sculpted
    band does, leaving a lit skin wedge between the lash and the lid crease (reads as a light line over the lash).
    Grow the lash out to the outer crease of the sculpted lash band (eye mode: designed iris / catchlight untouched)."""
    kw.setdefault("reach", 0.6); kw.setdefault("R", 2.0); kw.setdefault("half", 2.8)
    kw.setdefault("ppm", 120); kw.setdefault("smooth", 0.2)
    return crease_fill(sub, G2_C, yaw_n(20), seed_pt=(20.33, -13.31, 103.8), lab_in=BLACK, eye=True,
                       name="g2 lash inner part", log=log, dbg="work/g2_dbg.jpg", **kw)


# ------------------------------------------------------------------ eyeball sphere (white faces round an eye)
def eyeball(V, F, L, C, r=4.0, iters=3):
    """robust sphere fit to the white faces within r mm of C (area-weighted, refit on residual < 2 x median)"""
    c = V[F].mean(1); _, ar = r6.normals(V, F)
    m = (L == WHITE) & (np.linalg.norm(c - np.asarray(C, float), axis=1) < r)
    P, w = c[m], ar[m]
    for _ in range(iters):
        A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1); sw = np.sqrt(w)
        sol, *_ = np.linalg.lstsq(A * sw[:, None], b * sw, rcond=None)
        cc = sol[:3]; rr = float(np.sqrt(sol[3] + cc @ cc))
        res = np.abs(np.linalg.norm(P - cc, axis=1) - rr)
        k = res < max(2 * np.median(res), 0.02)
        P, w = P[k], w[k]
    return cc, rr, float(np.median(res))


def on_ball(sub, cc, rr, tol=0.12, cos_min=0.85):
    """faces ON the eyeball: centroid within tol mm of the sphere and normal radial (the lid rim's inner wall is not)"""
    V, F = sub["v"], sub["f"]; c = V[F].mean(1); fn, _ = r6.normals(V, F)
    d = c - cc; dist = np.linalg.norm(d, axis=1)
    return (np.abs(dist - rr) < tol) & ((fn * d).sum(1) / np.maximum(dist, 1e-9) > cos_min)


# ------------------------------------------------------------------ G3: his left eye, inner corner
G3_C = np.array([28.45, -15.5, 103.0])


def g3(sub, log=print, **kw):
    """owner G3 (his left eye, inner corner, diagonal circle): between the white and the lid there is ~0.25 mm of
    eyeball painted skin, so the hero sees white | light skin band | dark groove | lit rim.  The white grows to the
    groove crease where the eyeball meets the lid (watershed, eye=True); iris / catchlight / lash unchanged."""
    kw.setdefault("reach", 0.5); kw.setdefault("R", 1.9); kw.setdefault("half", 2.3); kw.setdefault("ppm", 120)
    kw.setdefault("smooth", 0.2)
    tol = kw.pop("ball_tol", 0.3); cmin = kw.pop("ball_cos", 0.9)
    cc, rr, res = eyeball(sub["v"], sub["f"], sub["l"], (30.5, -16.0, 103.5))
    log(f"    g3 eyeball: centre {np.round(cc, 3).tolist()} r {rr:.3f} median residual {res:.4f}")
    return crease_fill(sub, G3_C, yaw_n(20), seed_pt=(29.0, -15.9, 103.3), lab_in=WHITE, eye=True,
                       may_extra=lambda s: on_ball(s, cc, rr, tol, cmin), name="g3 inner corner white", log=log,
                       dbg="work/g3_dbg.jpg", **kw)


# ------------------------------------------------------------------ bride B1 / B2: white painted on the lid walls
BRIDE_EYES = {"R": (-12.6, -16.5, 93.3), "L": (0.2, -11.0, 91.8)}     # eyeguard.py centres
B1_C = (-8.4, -15.6, 91.7)


def ball_trim(sub, eye_C, R=4.2, level=None, wall_k=0.0, speck=0.05, region=None, fit_C=None, fit_r=4.5,
              name="ball trim", log=print):
    """the sclera white that runs up the lid walls (off the eyeball) goes back to skin, cut along the level set
    (distance to the fitted eyeball sphere) = level: the new white|skin edge follows the eyeball/lid groove exactly.
    Catchlights (white pieces not touching skin) are never candidates.  region(c) -> bool: optional extra limit."""
    import cut
    eye_C = np.asarray(eye_C, float)
    V, F, L = sub["v"], sub["f"], sub["l"]; c = V[F].mean(1)
    cc, rr, res = eyeball(V, F, L, eye_C if fit_C is None else fit_C, r=fit_r)
    lev = float(level) if level is not None else max(0.06, 3 * res)
    near = np.linalg.norm(c - eye_C, axis=1) < R
    if region is not None:
        near &= region(c)
    wm = (L == WHITE) & near & ~sub["cap"]
    comp, k = r6.components(F, wm)
    fa, fb = r6.adjacency(F)
    touch = np.zeros(max(k, 1), bool)
    for a, b in ((fa, fb), (fb, fa)):
        m = wm[a] & (L[b] == SKIN)
        touch[comp[a[m]]] = True
    cand = wm & (comp >= 0) & touch[np.maximum(comp, 0)]
    dv = np.linalg.norm(V - cc, axis=1) - rr
    fn, ar0 = r6.normals(V, F)                     # vertex normals (area-weighted) of the candidate faces
    vn = np.zeros_like(V); np.add.at(vn, F[cand].ravel(), np.repeat(fn[cand] * ar0[cand, None], 3, 0))
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    radv = (vn * (V - cc)).sum(1) / np.maximum(np.linalg.norm(V - cc, axis=1), 1e-9)
    sv = np.full(len(V), np.nan); vid = np.unique(F[cand]); sv[vid] = lev - dv[vid] - wall_k * (1 - radv[vid])
    V2, F2, arrs, ncut = cut.split(V, F, sv, [L, sub["cap"], sub["src"], sub["protect"], cand])
    L2, cap2, src2, prot2, cand2 = arrs
    s2v = np.full(len(V2), np.nan); s2v[:len(V)] = sv; s2v[len(V):] = 0.0
    fv = s2v[F2]
    off = cand2 & np.isfinite(fv).all(1) & (fv.mean(1) < 0)
    L2 = L2.copy(); L2[off] = SKIN
    # the trim must not leave skin crumbs inside the eye: new skin pieces < speck mm2 go back to their neighbour
    c2 = V2[F2].mean(1)
    reg = np.linalg.norm(c2 - eye_C, axis=1) < R + 0.5
    L2 = r6.clean_specks(V2, F2, L2, reg, labels=[SKIN], max_mm2=speck, keep=~off, log=log)
    off &= L2 == SKIN
    _, ar = r6.normals(V2, F2)
    mm2 = float(ar[off].sum())
    log(f"    {name}: ball centre {np.round(cc, 3).tolist()} r {rr:.3f} res {res:.4f} level {lev:.3f}: "
        f"{mm2:.3f} mm2 white -> skin, {ncut} faces cut")
    s2 = dict(sub); s2.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    return s2, dict(trim_mm2=round(mm2, 3), level=round(lev, 3), ball=[*np.round(cc, 3).tolist(), round(rr, 3)])


def b1(sub, log=print, **kw):
    """owner B1 (her right eye, lower inner corner).  Found: the sclera white runs up the lid walls (off the eyeball) in a
    thin band, seen as a separate white/grey sliver from y0..-35; trimmed back to the eyeball/lid groove (sphere level
    set, 0.2 mm2).  Limits (measured): the global sphere fits only within ~4.2 mm of the eye centre (R 5.0 / 6.5 cut
    1.5 / 2.4 mm2 of real sclera at the inner corner; a local fit cut a skin streak by the iris; a wall-normal term
    left skin crumbs by the lash); the grey crescent itself is the shaded deep-set eyeball and the lit bump at the
    corner is the sculpted lid rim (not paint)."""
    kw.setdefault("R", 4.2); kw.setdefault("wall_k", 0.0)
    return ball_trim(sub, BRIDE_EYES["R"], name="b1 right eye lid-wall white", log=log, **kw)


def b2(sub, log=print, **kw):
    """owner B2 (her left eye, lower outer corner): white sliver toward the hair = the same lid-wall white along the
    outer edge (trimmed like B1).  The white WEDGE between the cheek and the hair lock is background seen through a
    gap in the sculpt: not paint, cannot be fixed by colour (reported)."""
    kw.setdefault("R", 4.2); kw.setdefault("wall_k", 0.0)
    return ball_trim(sub, BRIDE_EYES["L"], name="b2 left eye lid-wall white", log=log, **kw)


# ------------------------------------------------------------------ B5: her right mouth corner, teeth end
B5_C = np.array([-9.6, -16.0, 85.2])          # map centre (yaw 20)
B5_Z = np.array([-10.3, -14.9, 85.45])         # change zone centre (between the corner and the first tooth)
B5_K = np.array([-11.16, -15.27, 85.98])       # the crescent's pin: 0.1 mm short of the corner pit (-11.25, -15.36, 86.05)


def b5(sub, log=print, half=2.0, ppm=160, scale=0.03, t_ridge=6.0, zone_r=1.35, share=0.3, deep=0.0, smooth_px=0.03,
       pin=True, facing=0.25, smooth=0.12, dbg="work/b5_dbg.jpg"):
    """owner B5 (her right mouth corner, left end of the teeth): the white stops ~0.9 mm short of the sculpted mouth
    corner and its top edge is a sawtooth below the lip crease; the skin wedge left in the slit reads as a dark smile
    line.  RULES 4.3: one smooth white crescent pinned at the corners, lips stay skin.  In a zone round the teeth end
    only: the sculpt creases (upper lip | teeth, teeth | lower lip, meeting at the corner) split the map into cells;
    cells that are mostly white (the teeth, with the skin wedge in the slit) become white, the lip cells skin, and a
    watershed puts the edge on the crease centre lines.  The rest of the crescent (approved) is never touched."""
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    pr = hmap.Proj(V, F, B5_C, yaw_n(20), [0, 0, 1], half, ppm, None)
    lab, ok = labmap(pr, L); W = pr.W
    cr = hmap.crease(pr.H, ppm, scale); crb = cv2.GaussianBlur(np.clip(cr, 0, 40), (0, 0), 1.0)
    ridge = crb > t_ridge
    zx, zy, _ = pr.pix(B5_Z[None]); yy, xx = np.mgrid[:W, :W]
    zone = np.hypot(xx - zx[0], yy - zy[0]) < zone_r * ppm
    cells = ok & ~ridge & zone
    lb, n = ndi.label(cells)
    cnt = np.bincount(lb.ravel(), minlength=n + 1); wc = np.bincount(lb.ravel(), (lab == WHITE).ravel(), minlength=n + 1)
    teeth_ids = np.flatnonzero((wc / np.maximum(cnt, 1) > share) & (np.arange(n + 1) > 0))
    teeth = np.isin(lb, teeth_ids)
    if pin:                                   # pin the crescent at the corner: a 1 px seed line from its tip
        kx, ky, _ = pr.pix(B5_K[None]); ys, xs = np.nonzero(teeth)
        j = np.argmin((xs - kx[0]) ** 2 + (ys - ky[0]) ** 2)
        line = np.zeros((W, W), np.uint8)
        cv2.line(line, (int(round(kx[0])), int(round(ky[0]))), (int(xs[j]), int(ys[j])), 1, 1)
        teeth |= (line > 0) & ok
    mk = np.zeros((W, W), np.int32)
    mk[~zone & ok & (lab != WHITE)] = 1; mk[~zone & ok & (lab == WHITE)] = 2
    mk[cells & ~teeth] = 1; mk[teeth] = 2; mk[~ok] = 1
    T = watershed(crb, mk) == 2
    T = ndi.gaussian_filter(T.astype(np.float32), max(smooth_px * ppm, 0.5)) > 0.5
    T = np.where(zone, T, ok & (lab == WHITE))
    if dbg:
        g = hmap.vis(np.clip(crb, 0, 30), 0, 15)
        hmap.contour(g, lab == WHITE, (0, 0, 255)); hmap.contour(g, T, (0, 255, 0)); hmap.contour(g, zone, (255, 0, 0))
        cv2.imwrite(dbg, g)
    fixed = sub["protect"] & ~np.isin(L, [SKIN, WHITE])
    fn0, ar0 = r6.normals(V, F)
    may = (np.linalg.norm(cen - B5_Z, axis=1) < zone_r + 0.1) & np.isin(L, [SKIN, WHITE]) & ~sub["cap"] & ~fixed
    may &= fn0 @ yaw_n(20) > facing           # grazing faces (the lips' inner walls) keep their labels
    w0 = float(ar0[(L == WHITE) & may].sum())
    s2, nf = relief.paint(sub, pr, T, 0.3, WHITE, SKIN, may, ppm, log=log, deep=deep)
    c2 = s2["v"][s2["f"]].mean(1)
    may2 = (np.linalg.norm(c2 - B5_Z, axis=1) < zone_r + 0.1)
    s2["l"] = r6.clean_specks(s2["v"], s2["f"], s2["l"], may2, labels=[SKIN, WHITE], max_mm2=0.02, log=log)
    if smooth:
        import csmooth
        fx = s2["protect"] & ~np.isin(s2["l"], [SKIN, WHITE])
        s2, _ = csmooth.smooth_line(s2, may2, WHITE, SKIN, sigma=smooth, min_len=0.5, name="b5 teeth end smooth",
                                    fixed=fx, artefact=0.02, keep_prot=False, log=log)
        c2 = s2["v"][s2["f"]].mean(1); may2 = (np.linalg.norm(c2 - B5_Z, axis=1) < zone_r + 0.1)
    _, ar = r6.normals(s2["v"], s2["f"])
    w1 = float(ar[(s2["l"] == WHITE) & may2].sum())
    log(f"    b5 teeth end: {len(teeth_ids)} teeth cells; white in zone {w0:.3f} -> {w1:.3f} mm2, +{nf} faces")
    return s2, dict(white_before=round(w0, 3), white_after=round(w1, 3), faces_added=nf)


# ------------------------------------------------------------------ B3 / B4: gold | skin edges at the neckline
def seg_dist(P, A, B):
    """distance of points P (k,3 or k,2) to the segment A-B"""
    A = np.asarray(A, float); B = np.asarray(B, float); d = B - A
    t = np.clip(((P - A) @ d) / max(d @ d, 1e-12), 0, 1)
    return np.linalg.norm(P - (A + t[:, None] * d), axis=1)


def crease_snap(sub, C, n, a=None, b=None, R=1.5, reach=0.4, half=2.2, ppm=120, scale=0.04, smooth=0.25, facing=0.2,
                deep=0.0, seg=None, name="crease snap", log=print, dbg=None):
    """the a|b edge (default gold|skin) inside a disk of R mm is moved onto the sculpt crease near it: watershed on
    the crease map, markers = a farther than `reach` mm from the edge (inside), b farther than reach and every other
    label (outside).  Two-way (relief.paint), only a / b faces turned to the map (facing), then csmooth."""
    a = GOLD if a is None else a; b = SKIN if b is None else b
    C = np.asarray(C, float); n = np.asarray(n, float); n = n / np.linalg.norm(n)
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    pr = hmap.Proj(V, F, C, n, [0, 0, 1], half, ppm, None)
    lab, ok = labmap(pr, L); W = pr.W
    A = ok & (lab == a); Bm = ok & (lab == b)
    edge = ndi.binary_dilation(A) & Bm | ndi.binary_dilation(Bm) & A
    dE = ndi.distance_transform_edt(~edge) / ppm
    cr = hmap.crease(pr.H, ppm, scale); crb = cv2.GaussianBlur(np.clip(cr, 0, 40), (0, 0), 1.0)
    yy, xx = np.mgrid[:W, :W]
    if seg is None:
        disk = np.hypot(xx - W / 2, yy - W / 2) < R * ppm
        in3 = lambda P: np.linalg.norm(P - C, axis=1) < R
    else:                                     # a capsule round the segment seg = (P0, P1) instead of a disk
        sx, sy, _ = pr.pix(np.asarray(seg, float))
        q = np.stack([xx.ravel(), yy.ravel()], 1).astype(float)
        disk = (seg_dist(q, (sx[0], sy[0]), (sx[1], sy[1])) < R * ppm).reshape(W, W)
        in3 = lambda P: seg_dist(P, seg[0], seg[1]) < R
    mk = np.zeros((W, W), np.int32)
    mk[~ok | (ok & ~A & ~Bm) | (Bm & (dE > reach)) | (~disk & Bm)] = 1
    mk[(A & (dE > reach)) | (~disk & A)] = 2
    M = watershed(crb, mk) == 2
    M = ndi.gaussian_filter(M.astype(np.float32), max(0.03 * ppm, 0.5)) > 0.5
    M = np.where(disk, M, A)
    fn0, ar0 = r6.normals(V, F)
    fixed = sub["protect"] & ~np.isin(L, [a, b])
    may = in3(cen) & np.isin(L, [a, b]) & ~sub["cap"] & ~fixed & (fn0 @ n > facing)
    old = L.copy()
    s2, nf = relief.paint(sub, pr, M, 0.6, a, b, may, ppm, log=log, deep=deep)
    c2 = s2["v"][s2["f"]].mean(1); reg = in3(c2)
    s2["l"] = r6.clean_specks(s2["v"], s2["f"], s2["l"], reg, labels=[a, b], max_mm2=0.03, log=log)
    if smooth:
        import csmooth
        fx = s2["protect"] & ~np.isin(s2["l"], [a, b])
        s2, _ = csmooth.smooth_line(s2, reg, a, b, sigma=smooth, min_len=0.6, name=name + " smooth", fixed=fx,
                                    artefact=0.03, keep_prot=False, log=log)
    if dbg:
        g = hmap.vis(np.clip(crb, 0, 30), 0, 15)
        hmap.contour(g, A, (0, 0, 255)); hmap.contour(g, M, (0, 255, 0)); hmap.contour(g, disk, (255, 0, 0))
        cv2.imwrite(dbg, g)
    _, ar = r6.normals(s2["v"], s2["f"]); reg = in3(s2["v"][s2["f"]].mean(1))
    ga = float(ar[(s2["l"] == a) & reg].sum()); g0 = float(ar0[(old == a) & in3(cen)].sum())
    log(f"    {name}: {g0:.3f} -> {ga:.3f} mm2 of label {a} in the disk, +{nf} faces")
    return s2, dict(a_before=round(g0, 3), a_after=round(ga, 3), faces_added=nf)


B4_C = np.array([-3.9, -3.3, 72.6])            # V neckline right arm (her left), up to the shoulder top
B4_SEG = (np.array([-4.41, -6.45, 71.16]), np.array([-3.45, -0.4, 73.85]))   # where the old edge leaves / rejoins the crease
B4_N = np.array([0.43, -0.52, 0.73])           # local surface normal: the crease map is made square-on


def b4(sub, log=print, **kw):
    """owner B4 (neckline, her left of the necklace): the strap's inner gold|skin edge is a sawtooth with a notch,
    0.1-0.3 mm off the sculpted strap edge (the valley between the shoulder skin and the strap): snap + smooth."""
    kw.setdefault("R", 0.9); kw.setdefault("half", 4.5); kw.setdefault("ppm", 90); kw.setdefault("reach", 0.6)
    return crease_snap(sub, B4_C, B4_N, seg=B4_SEG, name="b4 strap edge", log=log, dbg="work/b4_dbg.jpg", **kw)


B3_SEG = (np.array([-17.09, -11.19, 72.01]), np.array([-16.3, -10.6, 75.1]))   # cape | arm crease, up behind the curl
B3_C = (B3_SEG[0] + B3_SEG[1]) / 2


def b3_snap(sub, log=print, **kw):
    """REJECTED in r8 (kept for the record): snap the gold | skin edge onto the crease in the hero frame inside a
    0.6 mm capsule.  It changed 0.02 mm2, left the wedge (up to 1 mm wide) as it was and added 0.016 mm2 gold specks."""
    kw.setdefault("R", 0.6); kw.setdefault("half", 3.0); kw.setdefault("ppm", 110); kw.setdefault("reach", 0.35)
    return crease_snap(sub, B3_C, yaw_n(20), seg=B3_SEG, name="b3 cape edge", log=log, dbg="work/b3_dbg.jpg", **kw)


B3W_C = np.array([-17.0, -11.0, 73.8])          # front map centre
B3W_SEED = np.array([-16.797, -10.829, 74.799])  # a point inside the r7 skin wedge on the cape
B3W_L0 = np.array([-17.434, -11.013, 72.672])   # two points on the band's skin-side foot valley (front map)
B3W_L1 = np.array([-16.528, -10.995, 74.234])


def b3(sub, log=print, t_v=4.0, ppm=160, half=2.5, sep=0.05, keep_r=0.08, R=1.6, smooth=0.25, dbg="work/b3w_dbg.jpg"):
    """owner B3 (neckline, her right, under the hair curl): "skin wedge, ragged gold | skin".  The cape's edge is a raised
    band whose skin-side foot is a strong valley (front map, crease > t_v) running from her upper arm up under the
    curl.  r7's gold stopped up to 1 mm short of it near the curl: a 1.25 mm2 skin wedge ON the cape, with a ragged
    texture edge.  The skin is split by the valley; the part holding B3W_SEED, on the cape side of the band line
    (B3W_L0 -> B3W_L1 extended: past the band's tip the skin runs on round the curl = her shoulder top in the loop,
    which stays skin) is the wedge.  Watershed on the crease between gold + wedge and the other skin puts the edge in
    the valley; two-way paint inside the wedge grown by R mm, specks, csmooth."""
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    C = B3W_C; n = yaw_n(0)
    pr = hmap.Proj(V, F, C, n, [0, 0, 1], half, ppm, None)
    lab, ok = labmap(pr, L); W = pr.W
    A = ok & (lab == GOLD); Bm = ok & (lab == SKIN)
    cr = hmap.crease(pr.H, ppm, 0.05); crb = cv2.GaussianBlur(np.clip(cr, 0, 40), (0, 0), 1.0)
    valley = crb > t_v
    cut = Bm & ~ndi.binary_dilation(valley, iterations=max(1, int(sep * ppm)))
    cc, k = ndi.label(cut)
    qx, qy, _ = pr.pix(B3W_SEED[None]); sx, sy = int(round(qx[0])), int(round(qy[0]))
    wid = cc[sy, sx]
    if wid == 0:
        raise RuntimeError(f"b3: seed pixel {sx},{sy} is not in a skin part")
    Wg = cc == wid
    bx, by, _ = pr.pix(np.array([B3W_L0, B3W_L1]))
    yy, xx = np.mgrid[:W, :W]
    side = (bx[1] - bx[0]) * (yy - by[0]) - (by[1] - by[0]) * (xx - bx[0])
    Wg &= np.sign(side) == np.sign(side[sy, sx])
    wedge_mm2 = float(Wg.sum() / ppm ** 2)
    reg = ndi.binary_dilation(Wg, iterations=int(R * ppm)) & ok
    dV = ndi.distance_transform_edt(~valley) / ppm
    mk = np.zeros((W, W), np.int32)
    mk[(Bm & ~Wg & (dV > keep_r)) | ~ok | (ok & ~A & ~Bm) | (~reg & Bm)] = 1
    mk[((A | Wg) & (dV > keep_r)) | (~reg & A)] = 2
    M = watershed(crb, mk) == 2
    M = ndi.gaussian_filter(M.astype(np.float32), max(0.03 * ppm, 0.5)) > 0.5
    M = np.where(reg, M, A)
    fn0, ar0 = r6.normals(V, F)
    vis = np.zeros(len(F), bool); vis[np.unique(pr.ids[reg & ok])] = True
    px, py, _ = pr.pix(cen)
    inb = (px > 1) & (py > 1) & (px < W - 2) & (py < W - 2)
    inreg = np.zeros(len(F), bool); inreg[inb] = reg[np.round(py[inb]).astype(int), np.round(px[inb]).astype(int)]
    near = np.linalg.norm(cen - C, axis=1) < half * 1.5
    may = (vis | inreg) & near & np.isin(L, [GOLD, SKIN]) & ~sub["cap"] & (fn0 @ n > 0.1)
    old = L.copy()
    s2, nf = relief.paint(sub, pr, M, 0.6, GOLD, SKIN, may, ppm, log=log, deep=0.3)
    c2 = s2["v"][s2["f"]].mean(1)
    px, py, _ = pr.pix(c2); inb = (px > 1) & (py > 1) & (px < W - 2) & (py < W - 2)
    reg2 = ndi.binary_dilation(reg, iterations=int(0.2 * ppm))
    r3 = np.zeros(len(c2), bool); r3[inb] = reg2[np.round(py[inb]).astype(int), np.round(px[inb]).astype(int)]
    r3 &= np.linalg.norm(c2 - C, axis=1) < half * 1.5
    s2["l"] = r6.clean_specks(s2["v"], s2["f"], s2["l"], r3, labels=[GOLD, SKIN], max_mm2=0.03, log=log)
    if smooth:
        import csmooth
        fx = s2["protect"] & ~np.isin(s2["l"], [GOLD, SKIN])
        s2, _ = csmooth.smooth_line(s2, r3, GOLD, SKIN, sigma=smooth, min_len=0.6, name="b3 smooth", fixed=fx,
                                    artefact=0.03, keep_prot=False, log=log)
    _, ar = r6.normals(s2["v"], s2["f"]); c2 = s2["v"][s2["f"]].mean(1)
    g0 = float(ar0[(old == GOLD) & near].sum()); g1 = float(ar[(s2["l"] == GOLD) & (np.linalg.norm(c2 - C, axis=1) < half * 1.5)].sum())
    log(f"    b3 cape wedge: {k} skin parts, wedge {wedge_mm2:.2f} mm2; gold {g0:.3f} -> {g1:.3f} mm2 within "
        f"{half * 1.5:.2f} mm, +{nf} faces")
    if dbg:
        g = hmap.vis(np.clip(crb, 0, 30), 0, 15)
        hmap.contour(g, A, (0, 0, 255)); hmap.contour(g, Wg, (255, 0, 255)); hmap.contour(g, M, (0, 255, 0))
        hmap.contour(g, reg, (255, 0, 0)); cv2.circle(g, (sx, sy), 4, (0, 255, 255), -1)
        cv2.imwrite(dbg, g)
    return s2, dict(wedge_mm2=round(wedge_mm2, 3), gold_before=round(g0, 3), gold_after=round(g1, 3), faces_added=nf)
