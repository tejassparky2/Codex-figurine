"""r1k3: the owner's 4 circles on the BRIDE, on top of r1k2 (work/bride_k.npz), each a conforming cut traced on the
SCULPT in a front height map (hmap.Proj, couple_gown_sherwani/color_r6), only inside its box:
  1 R brow head = the full sculpted pad (band -> pad over HEAD_RAMP mm)          (black)
  2 R eye inner corner = lash continued along the sculpted upper lid to its end  (black)
  3 brow tails = brow continued along the sculpted crest to its end, >= TUBE mm  (black)
  4 nath = gold exactly where the sculpt stands > T0 above the skin base         (gold)
usage: k15_fix.py [diag]   ->  work/bride_k3.npz (+ _kind, _box), work/k15_<fix>.jpg debug maps, work/k15.json"""
import sys, json, os
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
sys.path.insert(0, '.')
import k_common as kc
from k_common import hc
from pipeline import conforming_cut as CC
hmap = hc.hmap; relief = hc.relief
WHO = "bride"; PPM = 160
SKIN, BLACK, WHITE, GOLD, RED = 0, 1, 2, 3, 5
HEAD_RAMP = (0.35, 0.95)     # mm from the R brow head: full pad inside 0.35, r1k2 band beyond 0.95
DMAX = 0.40                  # mm: pad depth below which the band already covers it
TUBE = 0.46                  # mm: min brow width along the tail crest (coordinator: >= ~0.45)
TAIL_TOL, TAIL_DEEP = float(os.environ.get("TAIL_TOL", 1.0)), float(os.environ.get("TAIL_DEEP", 1.0))
EXT_MAX = 1.25               # mm: crest reach past the painted tail (straight-line), both sides
T0 = 0.05                    # mm: nath = sculpt standing more than T0 above the skin base
DIAG = "diag" in sys.argv[1:]
LOG = {}


def log(*a):
    print(*a, flush=True)


def proj(V, F, a0, b0, half, sel=None):
    o, eu, ev, en, _ = hc.frame(WHO)
    return hmap.Proj(V, F, o + a0 * eu + b0 * ev, en, ev, half, PPM, sel)


def img_ab(pr):
    """a, b of every pixel (front frame)"""
    o, eu, ev, en, _ = hc.frame(WHO)
    W = pr.W; yy, xx = np.mgrid[0:W, 0:W]
    P = pr.P
    a = np.where(pr.ok, (P - o) @ eu, np.nan); b = np.where(pr.ok, (P - o) @ ev, np.nan)
    return a, b


def save_dbg(name, pr, Lim, B, extra=None, rel=None, rng=0.08):
    li = np.zeros(Lim.shape + (3,), np.uint8)
    for k, col in {0: (168, 186, 230), 1: (20, 20, 20), 2: (240, 240, 240), 3: (51, 204, 255), 5: (30, 30, 190)}.items():
        li[Lim == k] = col
    H = relief.fill_nan(np.where(pr.ok, pr.H, np.nan))
    gy, gx = np.gradient(H, 1 / pr.ppm); nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
    sh = np.clip(255 * (0.25 + 0.75 * (nz * 0.8 + (-gx * 0.4 + gy * 0.45) * nz)), 0, 255).astype(np.uint8)
    sh = cv2.cvtColor(sh, cv2.COLOR_GRAY2BGR)
    ims = [li, sh] + ([hmap.vis(rel, -rng, rng)] if rel is not None else [])
    for im in ims:
        hmap.contour(im, B, (0, 0, 255))
        if extra is not None:
            hmap.contour(im, extra, (0, 200, 0))
    cv2.imwrite(str(kc.WORK / f"k15_{name}.jpg"), np.concatenate(ims, 1))


class Mesh:
    def __init__(self):
        z = hc.load(WHO, kc.WORK / "bride_k.npz")
        self.z = z; self.V = z["V"].astype(np.float64); self.F = z["f"].astype(np.int64); self.L = z["l"].copy()
        self.kind = np.load(kc.WORK / "bride_k_kind.npy"); self.cap = z["cap"]
        self.box = np.zeros(len(self.F), np.int8); self.nv0 = len(self.V)
        self.parent = np.arange(len(self.F))

    def C(self):
        return self.V[self.F].mean(1)

    def cut_img(self, name, pr, sdf, allow, lab_in, lab_out_ok, tol=0.10, deep=None):
        """conforming cut along the image sdf = 0 (mm, < 0 inside) on the vertices of `allow` faces seen in the map;
        faces of allow (all vertices valid) inside -> lab_in; outside and lab_in -> keep unless lab_out_ok (bool per
        face: may lose lab_in -> SKIN)."""
        s = pr.vfield(self.V, self.F, sdf, allow, tol)
        self._split(name, s, allow, lab_in, lab_out_ok, (pr, sdf, deep) if deep else None)

    def _split(self, name, s, allow, lab_in, lab_out_ok, rest=None):
        s = s.copy(); s[np.abs(s) < 1e-6] = np.nan
        arrs = [self.L, self.cap, self.kind, self.box, self.parent, allow, lab_out_ok]
        V2, F2, a2, nc, info = CC.split(self.V, self.F, s, arrs, tmin=0.03, return_info=True)
        L2, cap2, kind2, box2, par2, allow2, out2 = a2
        s2 = np.full(len(V2), np.nan); s2[:len(self.V)] = s; s2[len(self.V):] = 0.0
        sv = s2[F2]; valid = np.isfinite(sv).all(1) & allow2
        inside = valid & (np.nanmean(np.where(np.isfinite(sv), sv, 0), 1) < 0)
        L2 = L2.copy()
        n_in = int((inside & (L2 != lab_in)).sum()); L2[inside] = lab_in
        go = valid & ~inside & (L2 == lab_in) & out2
        L2[go] = SKIN
        n_rest = 0
        if rest is not None:
            # allowed faces the map does not see (the far side of a sharp sculpted crest, its serrated teeth): label by
            # the centroid's position in the map when it lies within `deep` mm behind the visible surface
            pr, sdf, deep = rest
            rf = np.flatnonzero(allow2 & ~valid)
            if len(rf):
                Cr = V2[F2[rf]].mean(1); px, py, zz = pr.pix(Cr)
                inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
                Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
                Dm = np.full(len(rf), 1e9); Dm[inb] = ndi.map_coordinates(Dmin, [py[inb], px[inb]], order=0)
                near = inb & (zz <= Dm + deep)
                sv = np.full(len(rf), np.nan); sv[near] = ndi.map_coordinates(sdf, [py[near], px[near]], order=1, mode="nearest")
                fin = rf[near & (sv < 0)]
                n_rest = int((L2[fin] != lab_in).sum()); L2[fin] = lab_in
        self.V, self.F, self.L, self.cap, self.kind, self.box, self.parent = V2, F2, L2, cap2, kind2, box2, par2
        LOG.setdefault("cuts", {})[name] = dict(faces_cut=int(nc), to_lab_in=n_in, lab_in_to_skin=int(go.sum()), unseen_to_lab_in=n_rest,
                                                **{k: int(v) for k, v in info.items()})
        log(name, LOG["cuts"][name])

    def mark_box(self, bid, pr, Bzone):
        """faces whose centroid projects into Bzone and lies within 1.0 mm behind the visible surface"""
        C = self.C(); px, py, zz = pr.pix(C)
        inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
        Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
        ok = np.zeros(len(C), bool)
        q = np.flatnonzero(inb)
        inz = ndi.map_coordinates(Bzone.astype(np.float32), [py[q], px[q]], order=0) > 0.5
        dz = zz[q] - ndi.map_coordinates(Dmin, [py[q], px[q]], order=0)
        ok[q[inz & (dz < 1.0)]] = True
        self.box[ok & (self.box == 0)] = bid
        return ok


def lab_img(M, pr):
    fid = np.maximum(pr.ids, 0)
    return np.where(pr.ok, M.L[fid], -1), np.where(pr.ok, M.kind[fid], -1)


# ---------------------------------------------------------------------------------------------------------- fixes
def fix_head(M):
    """1: R brow head = full pad near the head, ramp to the r1k2 band"""
    pr = proj(M.V, M.F, -2.0, 2.1, 1.1)
    Lim, Kim = lab_img(M, pr)
    a, b = img_ab(pr)
    pad = Kim == 1
    a_head = np.nanmax(a[pad])
    da = a_head - a
    w = np.clip((HEAD_RAMP[1] - da) / (HEAD_RAMP[1] - HEAD_RAMP[0]), 0, 1); w = w * w * (3 - 2 * w)
    din = ndi.distance_transform_edt(pad) / PPM
    B = (pad & (din >= (1 - w) * DMAX)) | (pad & (Lim == BLACK))
    B = ndi.gaussian_filter(B.astype(np.float32), 0.04 * PPM) > 0.5
    B &= ndi.binary_dilation(pad, iterations=2)
    zone = ndi.binary_dilation(pad & (da < HEAD_RAMP[1] + 0.1), iterations=int(0.12 * PPM))
    inbox = M.mark_box(1, pr, zone)
    save_dbg("1_head", pr, Lim, B, zone)
    if DIAG:
        return
    sdf = hmap.sdf_of(B, PPM, 1.0)
    allow = inbox & (M.kind == 1) & np.isin(M.L, [SKIN, BLACK])
    M.cut_img("1_head", pr, sdf, allow, BLACK, np.zeros(len(M.F), bool))
    LOG["head"] = dict(a_head=float(a_head), pad_mm2_img=float(pad.sum() / PPM ** 2),
                       black_before_img=float(((Lim == BLACK) & pad).sum() / PPM ** 2), black_after_img=float(B.sum() / PPM ** 2))


def fit_path(pts_yx, start_yx, deg=3, n=200):
    """order skeleton pixels by geodesic distance from the pixel nearest start (8-neighbour graph), fit x(d), y(d)"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    P = np.asarray(pts_yx, float)
    if len(P) < 6:
        return None
    idx = {(int(y), int(x)): i for i, (y, x) in enumerate(P)}
    r, c, w = [], [], []
    for i, (y, x) in enumerate(P):
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                j = idx.get((int(y) + dy, int(x) + dx))
                if j is not None and j != i:
                    r.append(i); c.append(j); w.append(np.hypot(dy, dx))
    G = coo_matrix((w, (r, c)), shape=(len(P), len(P))).tocsr()
    i0 = int(np.argmin(np.hypot(P[:, 0] - start_yx[0], P[:, 1] - start_yx[1])))
    d = dijkstra(G, indices=i0)
    ok = np.isfinite(d); P, d = P[ok], d[ok]
    if len(P) < 6:
        return None
    dg = min(deg, max(1, len(P) // 10))
    cy = np.polyfit(d, P[:, 0], dg); cx = np.polyfit(d, P[:, 1], dg)
    t = np.linspace(0, d.max(), n)
    return np.stack([np.polyval(cy, t), np.polyval(cx, t)], 1), t / max(d.max(), 1e-9)


def draw_tube(shape, path, rad_px):
    img = np.zeros(shape, np.uint8)
    for (y, x), r in zip(path, np.broadcast_to(rad_px, (len(path),))):
        cv2.circle(img, (int(round(x)), int(round(y))), max(1, int(round(r))), 1, -1)
    return img.astype(bool)


def crest_tube(pr, Lim, Kim, tail_mask, box_mask, name):
    """the convex crest that continues the brow past its tail: ridge of the height map (negative concavity) in the
    box, the piece touching the tail, skeleton -> tube of radius TUBE/2"""
    H = relief.fill_nan(np.where(pr.ok, pr.H, np.nan))
    cv = -hmap.crease(H, PPM, 0.05)
    cv = cv2.GaussianBlur(cv.astype(np.float32), (0, 0), 0.03 * PPM)
    thr = float(np.percentile(cv[box_mask & pr.ok], 85))
    cand = (cv > thr) & box_mask & pr.ok & (Lim != WHITE)
    touch = ndi.binary_dilation(tail_mask, iterations=int(0.12 * PPM))
    lb, k = ndi.label(cand)
    if k == 0:
        return None, cv, thr
    ov = ndi.sum(touch, lb, range(1, k + 1))
    if ov.max() == 0:
        return None, cv, thr
    R = lb == 1 + int(np.argmax(ov))
    sk = skeletonize(R)
    sk &= ndi.distance_transform_edt(~tail_mask) / PPM <= EXT_MAX     # same reach both sides
    bsk = skeletonize(tail_mask)
    ys, xs = np.nonzero(sk | bsk)
    dt = ndi.distance_transform_edt(~sk) / PPM
    far = np.argmax(np.where(bsk[ys, xs], dt[ys, xs], -1))          # band skeleton point farthest from the crest
    fp = fit_path(np.stack([ys, xs], 1), (ys[far], xs[far]))
    if fp is None:
        return None, cv, thr
    path, q = fp
    tube = draw_tube(R.shape, path, TUBE / 2 * PPM)
    return tube, cv, thr


def fix_tail(M, side, bid, a0, b0, half, dirn):
    pr = proj(M.V, M.F, a0, b0, half)
    Lim, Kim = lab_img(M, pr)
    a, b = img_ab(pr)
    kk = 1 if side == "R" else 2
    pad = Kim == kk; blk = pad & (Lim == BLACK)
    ae = np.nanmax(a[blk]) if dirn > 0 else np.nanmin(a[blk])           # tail end of the brow paint
    dtail = (a - ae) * dirn                                              # > 0 beyond the tail
    tail = blk & (dtail > -0.7)
    hair = ndi.binary_dilation(Lim == BLACK & ~pad, iterations=0) if False else ((Lim == BLACK) & ~pad)
    eyez = ndi.binary_dilation(np.isin(Kim, [3, 4]), iterations=int(0.5 * PPM))
    box_mask = (dtail > -0.05) & (dtail < 1.8) & ~ndi.binary_dilation(hair, iterations=int(0.15 * PPM)) & (Kim < 3) & ~eyez
    tube, cv, thr = crest_tube(pr, Lim, Kim, tail, box_mask, side)
    if tube is None:
        log(f"tail {side}: no crest found"); LOG[f"tail_{side}"] = "no crest"; return
    # the band near the tail also >= TUBE: tube along the band's own skeleton there
    B = blk | tube
    B = ndi.gaussian_filter(B.astype(np.float32), 0.05 * PPM) > 0.5
    B &= ~ndi.binary_dilation(hair, iterations=int(0.08 * PPM)) & pr.ok
    zone = ndi.binary_dilation((B & ~blk) | (blk & (dtail > -1.3)), iterations=int(0.12 * PPM)) & ~hair
    inbox = M.mark_box(bid, pr, zone)
    ext = B & ~blk
    save_dbg(f"3_tail_{side}", pr, Lim, B, zone, rel=cv, rng=max(abs(thr) * 2, 1))
    LOG[f"tail_{side}"] = dict(a_tail_end=float(ae), crest_thr=round(thr, 3), new_black_img_mm2=round(float(ext.sum()) / PPM ** 2, 3),
                               ext_len_mm=round(float(np.nanmax(np.where(ext, dtail, np.nan))) if ext.any() else 0, 3))
    log(f"tail {side}", LOG[f"tail_{side}"])
    if DIAG:
        return
    sdf = hmap.sdf_of(B, PPM, 1.0)
    allow = inbox & np.isin(M.L, [SKIN, BLACK]) & (M.kind < 3) & ((M.kind == kk) | (M.L == SKIN))
    M.cut_img(f"3_tail_{side}", pr, sdf, allow, BLACK, np.zeros(len(M.F), bool), tol=TAIL_TOL, deep=TAIL_DEEP)


def fix_corner(M):
    """2: R eye inner corner: lash continued along the sculpted upper-lid ridge (raised band in the relief) to its
    end, tapering from the lash end width to 0.12 mm"""
    pr = proj(M.V, M.F, -2.5, 0.1, 0.8)
    Lim, Kim = lab_img(M, pr)
    a, b = img_ab(pr)
    eyez = Kim == 3
    lash = eyez & (Lim == BLACK) & (b > 0.05)
    a_end = np.nanmax(a[lash])
    H = relief.fill_nan(np.where(pr.ok, pr.H, np.nan))
    base = cv2.GaussianBlur(H.astype(np.float32), (0, 0), 0.25 * PPM); rel = H - base
    lash_end = lash & (a > a_end - 0.25)
    bm = (a > a_end - 0.1) & (a < a_end + 0.75) & pr.ok & (Lim != WHITE)
    cv = -hmap.crease(H, PPM, 0.04); cv = cv2.GaussianBlur(cv.astype(np.float32), (0, 0), 0.02 * PPM)
    thr = float(np.percentile(cv[bm], 80))
    cand = (cv > thr) & bm
    lb, k = ndi.label(cand); touch = ndi.binary_dilation(lash_end, iterations=int(0.06 * PPM))
    ov = ndi.sum(touch, lb, range(1, k + 1)) if k else np.zeros(0)
    if not k or ov.max() == 0:
        log("corner: no ridge"); LOG["corner"] = "no ridge"; save_dbg("2_corner", pr, Lim, lash, None, rel=cv, rng=max(thr * 2, 1)); return
    R = lb == 1 + int(np.argmax(ov))
    sk = skeletonize(R)
    ys, xs = np.nonzero(sk); keep = a[ys, xs] > a_end - 0.03; ys, xs = ys[keep], xs[keep]
    dl = ndi.distance_transform_edt(~lash_end) / PPM
    L_ext = float(dl[ys, xs].max()) if len(ys) else 0.3
    lw_end = 0.26
    st = np.argmin(dl[ys, xs]) if len(ys) else 0
    fp = fit_path(np.stack([ys, xs], 1), (ys[st], xs[st]), deg=2)
    if fp is None:
        log("corner: path fit failed"); LOG["corner"] = "fit failed"; return
    path, q = fp
    tube = draw_tube(R.shape, path, (0.13 - 0.06 * q) * PPM)
    B = (lash & (a > a_end - 0.6)) | (tube & (Lim != WHITE))
    B = ndi.gaussian_filter(B.astype(np.float32), 0.03 * PPM) > 0.5
    B &= ~(Lim == WHITE)
    zone = ndi.binary_dilation(B & (a > a_end - 0.6), iterations=int(0.08 * PPM)) & (Lim != WHITE)
    inbox = M.mark_box(2, pr, zone)
    save_dbg("2_corner", pr, Lim, B, zone, rel=cv, rng=max(thr * 2, 1))
    LOG["corner"] = dict(a_lash_end=float(a_end), ridge_len_mm=round(L_ext, 3), lash_end_w=round(lw_end, 3),
                         new_black_img_mm2=round(float((B & ~lash).sum()) / PPM ** 2, 3))
    log("corner", LOG["corner"])
    if DIAG:
        return
    sdf = hmap.sdf_of(B, PPM, 1.0)
    allow = inbox & (M.kind == 3) & np.isin(M.L, [SKIN, BLACK]) | (inbox & (M.kind == 0) & (M.L == SKIN))
    M.cut_img("2_corner", pr, sdf, allow, BLACK, np.zeros(len(M.F), bool))


def fix_nath(M):
    """4: gold = sculpt standing > T0 above the skin base (biharmonic fill under the nath), per vertex in 3D"""
    pr = proj(M.V, M.F, 2.0, -3.7, 2.2)
    Lim, Kim = lab_img(M, pr)
    gold = Lim == GOLD
    lb, k = ndi.label(gold); gold = lb == 1 + int(np.argmax(ndi.sum(gold, lb, range(1, k + 1))))
    Mk = ndi.binary_dilation(gold, iterations=int(0.35 * PPM)) & pr.ok
    H = np.where(pr.ok, pr.H, np.nan)
    base = hmap.biharm(H, Mk); rel = H - base
    zone = ndi.binary_dilation(gold, iterations=int(0.3 * PPM)) & pr.ok
    inbox = M.mark_box(4, pr, zone)
    B = (rel > T0) & zone & ndi.binary_dilation(gold, iterations=max(1, int(0.08 * PPM)))
    lb, k = ndi.label(B); ov = ndi.sum(gold, lb, range(1, k + 1)) if k else np.zeros(0)
    B = np.isin(lb, 1 + np.flatnonzero(ov > 0.2 * np.bincount(lb.ravel(), minlength=k + 1)[1:]))
    # per vertex: relief above the base at the vertex's projection, for vertices seen in the map (depth match)
    allow = inbox & np.isin(M.L, [SKIN, GOLD])
    vid = np.unique(M.F[allow])
    px, py, zz = pr.pix(M.V[vid])
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 3)
    Dm = ndi.map_coordinates(Dmin, [py, px], order=0)
    seen = zz <= Dm + 0.10
    o, eu, ev, en, _ = hc.frame(WHO)
    hv = (M.V[vid] - pr.c) @ pr.n
    bv = ndi.map_coordinates(relief.fill_nan(base), [py, px], order=1)
    gsd = hmap.sdf_of(ndi.binary_dilation(gold, iterations=max(1, int(0.08 * PPM))), PPM, 1.0)
    sg = ndi.map_coordinates(gsd, [py, px], order=1, mode='nearest')
    s = np.full(len(M.V), np.nan); s[vid[seen]] = np.maximum(T0 - (hv - bv), sg)[seen]
    # diagnosis: faces now gold but standing < T0 (gold on skin) / skin faces standing > T0 (skin on the nath)
    C = M.C(); f_al = np.flatnonzero(allow)
    pxc, pyc, zc = pr.pix(C[f_al]); seenf = zc <= ndi.map_coordinates(Dmin, [pyc, pxc], order=0) + 0.10
    relf = (C[f_al] - pr.c) @ pr.n - ndi.map_coordinates(relief.fill_nan(base), [pyc, pxc], order=1)
    ar = hc.r1e.areas(M.V, M.F)[f_al]
    sgf = ndi.map_coordinates(gsd, [pyc, pxc], order=1, mode='nearest')
    g_low = seenf & (M.L[f_al] == GOLD) & (relf < T0); s_hi = seenf & (M.L[f_al] == SKIN) & (relf > T0) & (sgf < 0)
    LOG["nath"] = dict(T0=T0, gold_on_skin_mm2=round(float(ar[g_low].sum()), 4), gold_on_skin_faces=int(g_low.sum()),
                       skin_on_nath_mm2=round(float(ar[s_hi].sum()), 4), skin_on_nath_faces=int(s_hi.sum()),
                       gold_faces_hidden_kept=int((~seenf & (M.L[f_al] == GOLD)).sum()),
                       peak_mm=round(float(np.nanpercentile(rel[gold], 95)), 3))
    log("nath", LOG["nath"])
    save_dbg("4_nath", pr, Lim, B, gold, rel=rel, rng=0.15)
    if DIAG:
        return
    # The relief iso-line cut (M._split on s) was TRIED and FAILED: on the steep right walls of the chain the
    # biharmonic base (cheek rising) sits too high, relief < T0, and it stripped gold off real beads (k13_after.jpg,
    # run 1).  Kept fix = only gold that is (a) thin in the front map (outside an opening of 0.05 mm) AND (b) at skin
    # level (relief < T0): the tick on the skin left of the top bead; separate gold flecks go in the island clean-up.
    op = ndi.binary_opening(gold, iterations=max(1, int(0.05 * PPM)))
    thin = gold & ~op
    tf = np.flatnonzero(allow & (M.L == GOLD))
    pxt, pyt, zt = pr.pix(C[tf]) if len(C) == len(M.F) else pr.pix(M.C()[tf])
    inb = (pxt > 1) & (pyt > 1) & (pxt < pr.W - 2) & (pyt < pr.W - 2)
    th = np.zeros(len(tf), bool); th[inb] = ndi.map_coordinates(thin.astype(np.float32), [pyt[inb], pxt[inb]], order=0) > 0.5
    rl = np.full(len(tf), 9.0)
    rl[inb] = ((M.C()[tf[inb]] - pr.c) @ pr.n) - ndi.map_coordinates(relief.fill_nan(base), [pyt[inb], pxt[inb]], order=1)
    go = tf[th & (rl < T0)]
    LOG["nath"]["tick_faces_to_skin"] = int(len(go)); LOG["nath"]["tick_mm2"] = round(float(hc.r1e.areas(M.V, M.F)[go].sum()), 4)
    M.L[go] = SKIN
    log("nath tick", LOG["nath"]["tick_faces_to_skin"], LOG["nath"]["tick_mm2"])


def main():
    M = Mesh()
    nf0 = len(M.F); L0 = M.L.copy()
    fix_nath(M)
    fix_head(M)
    if "notails" not in sys.argv[1:]:   # tries 1-2 split into strips (skin crack along the serrated crest: unseen
        fix_tail(M, "L", 3, 5.4, 2.1, 1.6, +1)   # far-side faces); fixed with tol 0.6 + unseen faces by centroid
        fix_tail(M, "R", 5, -6.1, 1.9, 1.6, -1)
    fix_corner(M)
    if DIAG:
        json.dump(LOG, open(kc.WORK / "k15_diag.json", "w"), indent=1); return
    # island clean-up inside the boxes (< 0.06 mm2 -> longest-border label), as k7
    import k7_cut as k7
    M.L, isl = k7.clean_islands(M.V, M.F, M.L, M.box > 0)
    LOG["islands"] = isl
    to_part = hc.r1e.to_part if hasattr(hc.r1e, "to_part") else None
    z = M.z
    newV = M.V[M.nv0:]
    vpart = np.concatenate([z["v"], hc.r1e.to_part(newV, WHO).astype(z["v"].dtype)])
    np.savez(kc.WORK / "bride_k3.npz", v=vpart, f=M.F.astype(z["f"].dtype), l=M.L.astype(z["l"].dtype), cap=M.cap)
    np.save(kc.WORK / "bride_k3_kind.npy", M.kind); np.save(kc.WORK / "bride_k3_box.npy", M.box)
    np.save(kc.WORK / "bride_k3_parent.npy", M.parent)
    LOG.update(faces=[nf0, len(M.F)], verts=[M.nv0, len(M.V)])
    json.dump(LOG, open(kc.WORK / "k15.json", "w"), indent=1, default=float)
    log("saved", LOG["faces"], LOG["verts"])


if __name__ == "__main__":
    main()
