"""r1l: colour follows the clay, both people, on the r1j READY finals (color_r1j/ready/final/<who>.npz), conforming cuts
(pipeline/conforming_cut via k15_fix.Mesh) in front height maps of the face frame (hmap.Proj, glasses hidden):
  eyes (both people, both eyes; l1_clay.eye_open = the sculpted eyeball opening: watershed of the crease map between
       the iris centre and the raised lid arcs, contour smoothed OPEN_SIG mm):
       1 white = the opening: seen faces inside -> white; white outside -> black on the upper lid / corners (the lash
         reaches the opening), skin on the lower lid
       2 iris = ONE radius per person (mean of the two r1j irises), centred across the opening (same gaze), height set
         so both eyes show the same visible area (disk n opening), black
       3 lash band = LASH_W mm outside the upper opening contour + CORNER_W mm round both corners -> black (the lash
         follows the sculpted lid into both corners)
  bride only, the r1k3 clay-tracing fixes: brow tails to the end of the sculpted crest (k15.fix_tail), R eye inner
       corner lash along the lid ridge (k15.fix_corner), nath tick (k15.fix_nath)
  islands < 0.06 mm2 in the boxes (k7.clean_islands).  The glasses frame, the cap and everything outside the boxes keep
  their labels (faces may be split).
usage: l2_fix.py who [who]  ->  work/<who>_l.npz (+ _parent, _box), work/l2_<who>.json"""
import sys, json, os
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, '.')
import k_common as kc
from k_common import hc
import k15_fix as k15
import l1_clay as C1
from pipeline import conforming_cut as CC
hmap = hc.hmap
SKIN, BLACK, WHITE = 0, 1, 2
PPM = C1.PPM
OPEN_SIG = float(os.environ.get("OPEN_SIG", 0.12))
LASH_W, CORNER_W, CORNER_R, UP_REACH = 0.12, 0.08, 0.30, 0.25
LASH_SIG = 0.05
LOG = {}
MODE = os.environ.get("L_MODE", "clay")   # clay = full r1l; iris = r1j eye whites / lash kept, only the irises evened (variant li)
OUT = {"clay": "l", "iris": "li"}[MODE]
_orig_dbg = k15.save_dbg
k15.save_dbg = lambda name, *a, **k: _orig_dbg("l2_" + name, *a, **k)


def log(*a):
    print(*a, flush=True)


def largest_(M):
    lb, k = ndi.label(M)
    return lb == 1 + int(np.argmax(ndi.sum(M, lb, range(1, k + 1)))) if k else M


def smooth_mask(B, sig_mm, ppm=PPM):
    cn, _ = cv2.findContours(B.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cn, key=len)[:, 0, :].astype(float)
    k = sig_mm * ppm
    cs = np.stack([ndi.gaussian_filter1d(c[:, i], k, mode="wrap") for i in range(2)], 1)
    out = np.zeros(B.shape, np.uint8)
    cv2.fillPoly(out, [np.round(cs * 8).astype(np.int32)], 1, shift=3)
    return out.astype(bool)


class MeshL(k15.Mesh):
    def __init__(self, who):
        z = hc.load(who, kc.FINAL / f"{who}.npz")
        self.who = who; self.z = z
        self.V = z["V"].astype(np.float64); self.F = z["f"].astype(np.int64); self.L = z["l"].copy()
        self.cap = z["cap"].astype(bool); self.L0 = z["l"].copy()
        self.m0 = kc.masks(who, z)
        self.kind = np.zeros(len(self.F), np.int8); self.box = np.zeros(len(self.F), np.int8)
        self.nv0 = len(self.V); self.parent = np.arange(len(self.F))
        self.outlab = np.zeros(len(self.F), np.int8)

    def m(self):
        return {"frame": self.m0["frame"][self.parent], "eye": self.m0["eye"][self.parent]}

    def zc(self):
        return dict(V=self.V, f=self.F, l=self.L, cap=self.cap)

    def fixed(self):
        return self.m()["frame"] | self.cap

    def _split(self, name, s, allow, lab_in, lab_out_ok, rest=None):
        """k15 split, but faces leaving lab_in take self.outlab (per face) instead of skin"""
        allow = allow & ~self.fixed()
        s = s.copy(); s[np.abs(s) < 1e-6] = np.nan
        arrs = [self.L, self.cap, self.kind, self.box, self.parent, allow, lab_out_ok, self.outlab]
        V2, F2, a2, nc, info = CC.split(self.V, self.F, s, arrs, tmin=0.03, return_info=True)
        L2, cap2, kind2, box2, par2, allow2, out2, ol2 = a2
        s2 = np.full(len(V2), np.nan); s2[:len(self.V)] = s; s2[len(self.V):] = 0.0
        sv = s2[F2]; valid = np.isfinite(sv).all(1) & allow2
        inside = valid & (np.nanmean(np.where(np.isfinite(sv), sv, 0), 1) < 0)
        L2 = L2.copy()
        n_in = int((inside & (L2 != lab_in)).sum()); L2[inside] = lab_in
        go = valid & ~inside & (L2 == lab_in) & out2
        L2[go] = ol2[go]
        n_rest = 0
        if rest is not None:
            pr, sdf, deep = rest
            rf = np.flatnonzero(allow2 & ~valid)
            if len(rf):
                Cr = V2[F2[rf]].mean(1); px, py, zz = pr.pix(Cr)
                inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
                Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
                Dm = np.full(len(rf), 1e9); Dm[inb] = ndi.map_coordinates(Dmin, [py[inb], px[inb]], order=0)
                near = inb & (zz <= Dm + deep)
                sv_ = np.full(len(rf), np.nan); sv_[near] = ndi.map_coordinates(sdf, [py[near], px[near]], order=1, mode="nearest")
                fin = rf[near & (sv_ < 0)]
                n_rest = int((L2[fin] != lab_in).sum()); L2[fin] = lab_in
        self.V, self.F, self.L, self.cap, self.kind, self.box, self.parent = V2, F2, L2, cap2.astype(bool), kind2, box2, par2
        self.outlab = ol2
        LOG.setdefault("cuts", {})[name] = dict(faces_cut=int(nc), to_lab_in=n_in, lab_in_out=int(go.sum()), unseen_to_lab_in=n_rest,
                                                **{k: int(v) for k, v in info.items()})
        log(name, LOG["cuts"][name])

    def faces_in(self, pr, zone, deep=1.0):
        C = self.C(); px, py, zz = pr.pix(C)
        inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
        Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
        ok = np.zeros(len(C), bool); q = np.flatnonzero(inb)
        inz = ndi.map_coordinates(zone.astype(np.float32), [py[q], px[q]], order=0) > 0.5
        dz = zz[q] - ndi.map_coordinates(Dmin, [py[q], px[q]], order=0)
        ok[q[inz & (dz < deep)]] = True
        return ok


# ------------------------------------------------------------------------------------------------------------ eyes
def inside_open(M, pr, s_open):
    """faces whose centroid projects inside the opening (the iris black there must stay)"""
    Cf = M.C(); px, py, _ = pr.pix(Cf)
    inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    o = np.zeros(len(Cf), bool); q = np.flatnonzero(inb)
    o[q] = ndi.map_coordinates(s_open, [py[q], px[q]], order=1) < 0.02
    return o

def eye_plan(M, side, Dsh):
    who = M.who; eg = C1.eye_geo(who)
    pr, d, inf = C1.eye_open(M.zc(), M.m(), who, side, M.L, eg, Ls=M.L0[M.parent], D_force=Dsh)
    W = smooth_mask(d["open"], OPEN_SIG) & pr.ok
    A, Bb = d["A"], d["B"]
    if MODE == "iris":
        L0i = np.where(pr.ok, M.L0[M.parent][np.maximum(pr.ids, 0)], -1)
        ej_ = json.load(open(kc.WORK / f"eyes_{who}.json"))[side]
        c0 = np.array(ej_["iris_centre_ab"]); r0 = ej_["iris_r"]
        Wc = ndi.binary_dilation(W, iterations=3)
        old_iris = (L0i == BLACK) & (np.nan_to_num(np.hypot(A - c0[0], Bb - c0[1]), nan=9) < r0 + 0.03) & Wc
        e0 = ndi.binary_fill_holes(ndi.binary_closing((L0i == WHITE) | old_iris, iterations=2))
        W = largest_(e0)
        d = dict(d, open=W)
    ys, xs = np.nonzero(W); aa = A[ys, xs]
    i0, i1 = int(np.argmin(aa)), int(np.argmax(aa))
    P0 = np.array([A[ys[i0], xs[i0]], Bb[ys[i0], xs[i0]]]); P1 = np.array([A[ys[i1], xs[i1]], Bb[ys[i1], xs[i1]]])
    # current iris (r1j): black inside the opening, the piece at the iris centre
    Lim = d["Lim"]
    c = eg[side]["c"]
    ib = ndi.binary_erosion(W, iterations=2) & (Lim == BLACK)
    lb, k = ndi.label(ib)
    dc = np.nan_to_num((A - c[0]) ** 2 + (Bb - c[1]) ** 2, nan=99)
    cy, cx = np.unravel_index(np.argmin(np.where(ib, dc, 99)), dc.shape)
    iris0 = lb == lb[cy, cx]
    iy, ix = np.nonzero(iris0)
    ic0 = np.array([A[iy, ix].mean(), Bb[iy, ix].mean()])
    cam = dict(a0=inf["a0"], b0=float(c[1] + 0.2), half=2.6)
    We = ndi.binary_erosion(d["open"], iterations=max(1, int(round(C1.TOL * PPM))))   # the clay check's iris window
    L0im = np.where(pr.ok, M.L0[M.parent][np.maximum(pr.ids, 0)], -1)
    return dict(pr=pr, W=W, We=We, L0im=L0im, A=A, B=Bb, P0=P0, P1=P1, c_old=c, ic0=ic0, cam=cam, iris0_mm2=float(iris0.sum()) / PPM ** 2)


def vis_area(p, ac, bc, r):
    return float(((np.hypot(p["A"] - ac, p["B"] - bc) < r) & p["We"]).sum()) / PPM ** 2


def plan_irises(M):
    who = M.who
    ej = json.load(open(kc.WORK / f"eyes_{who}.json"))
    r = 0.5 * (ej["R"]["iris_r"] + ej["L"]["iris_r"])
    Dsh = C1.shared_depth(M.zc(), M.m(), who, M.L, C1.eye_geo(who), Ls=M.L0[M.parent])
    LOG[f"lower_lid_depth_{who}"] = round(Dsh, 3)
    P = {s: eye_plan(M, s, Dsh) for s in ("R", "L")}
    for s, p in P.items():
        p["ac"] = 0.5 * (p["P0"][0] + p["P1"][0])
        p["area_keep_b"] = vis_area(p, p["ac"], p["c_old"][1], r)
    T = 0.5 * (P["R"]["area_keep_b"] + P["L"]["area_keep_b"])
    for s, p in P.items():
        bs = p["c_old"][1] + np.arange(-0.3, 0.3001, 0.005)
        ar = np.array([vis_area(p, p["ac"], b, r) for b in bs])
        cost = np.abs(ar - T) / T + 0.02 * np.abs(bs - p["c_old"][1])
        j = int(np.argmin(cost)); p["bc"] = float(bs[j]); p["area"] = float(ar[j])
    LOG[f"iris_{who}"] = dict(r=round(r, 4), target_visible_mm2=round(T, 4),
                              **{s: dict(old_centre=np.round(p["c_old"], 3).tolist(), old_visible_mm2=round(p["iris0_mm2"], 3),
                                         new_centre=[round(p["ac"], 3), round(p["bc"], 3)], new_visible_mm2=round(p["area"], 4),
                                         opening_corners=[np.round(p["P0"], 3).tolist(), np.round(p["P1"], 3).tolist()])
                                 for s, p in P.items()})
    log("irises", json.dumps(LOG[f"iris_{who}"]))
    return P, r


def eye_cut(M, side, p, r, bid):
    who = M.who; cam = p["cam"]
    W, A, Bb = p["W"], p["A"], p["B"]
    pr = C1.proj(M.zc(), who, cam["a0"], cam["b0"], cam["half"], PPM, sel=~M.m()["frame"])
    ok = pr.ok
    # zones
    ell = ((A - cam["a0"]) / (0.5 * (p["P1"][0] - p["P0"][0]) + 0.55)) ** 2 + ((Bb - p["c_old"][1]) / 1.45) ** 2
    zone = (np.nan_to_num(ell, nan=9) < 1.0) & ok
    inb = M.faces_in(pr, zone, deep=1.0)
    M.box[inb & (M.box == 0)] = bid; M.kind[inb & (M.kind == 0)] = 3 if side == "R" else 4
    # white leaving the opening: black on the upper lid margin (within UP_REACH of the opening: the lash reaches the
    # eyeball), skin elsewhere (lower lid, past the corners: the corner itself gets the thin lash band of step 3)
    dout_img = ndi.distance_transform_edt(~W) / PPM
    tt_img = (A - p["P0"][0]) / max(p["P1"][0] - p["P0"][0], 1e-6)
    up_img = np.nan_to_num(Bb, nan=-9) > p["P0"][1] + tt_img * (p["P1"][1] - p["P0"][1])
    cd_img = np.nan_to_num(np.minimum(np.hypot(A - p["P0"][0], Bb - p["P0"][1]), np.hypot(A - p["P1"][0], Bb - p["P1"][1])), nan=9)
    blackout = up_img & (dout_img < UP_REACH) & (cd_img > CORNER_R)
    Cf = M.C(); px, py, _ = pr.pix(Cf)
    inb_ = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    bo = np.zeros(len(Cf), bool); q = np.flatnonzero(inb_)
    bo[q] = ndi.map_coordinates(blackout.astype(np.float32), [py[q], px[q]], order=0) > 0.5
    M.outlab = np.where(bo, BLACK, SKIN).astype(np.int8)
    # 1 opening = white
    s_open = hmap.sdf_of(W, PPM, 1.5)
    if MODE == "iris":
        # variant li: the r1j eye white region stays; the r1j iris inside it -> white, then the new iris
        allow = inb & np.isin(M.L, [BLACK, WHITE]) & inside_open(M, pr, s_open)
        s_in = s_open.copy()
        M.cut_img(f"{who}_{side}_open", pr, s_in, allow, WHITE, np.zeros(len(M.F), bool), tol=0.10)
        pr = C1.proj(M.zc(), who, cam["a0"], cam["b0"], cam["half"], PPM, sel=~M.m()["frame"])
        sd = np.where(pr.ok, np.hypot(A - p["ac"], Bb - p["bc"]) - r, 9.0).astype(np.float32)
        inb = M.box == bid
        M.cut_img(f"{who}_{side}_iris", pr, np.maximum(sd, s_open), inb & np.isin(M.L, [WHITE, BLACK]), BLACK,
                  np.zeros(len(M.F), bool), tol=0.10)
        M.outlab[:] = SKIN
        return
    allow = inb & np.isin(M.L, [SKIN, BLACK, WHITE])
    M.cut_img(f"{who}_{side}_open", pr, s_open, allow, WHITE, allow & (M.L == WHITE), tol=0.10)
    # 2 iris = disk n opening
    pr = C1.proj(M.zc(), who, cam["a0"], cam["b0"], cam["half"], PPM, sel=~M.m()["frame"])
    sd = np.where(pr.ok, np.hypot(A - p["ac"], Bb - p["bc"]) - r, 9.0).astype(np.float32)
    s_iris = np.maximum(sd, s_open)
    inb = M.box == bid
    allow = inb & np.isin(M.L, [WHITE, BLACK])
    M.cut_img(f"{who}_{side}_iris", pr, s_iris, allow, BLACK, np.zeros(len(M.F), bool), tol=0.10)
    # 3 lash = ONE piece outside the opening: closing of (r1j lash outside the opening + the r1j white that sat on the
    # upper lid margin + a LASH_W band on the upper contour + CORNER_W round both corners), contour smoothed
    # LASH_SIG: black inside; black outside it in the eye zone -> skin (try 1 left a skin sliver between the old lash
    # and the new band, and loose black flecks at the outer corners)
    pr = C1.proj(M.zc(), who, cam["a0"], cam["b0"], cam["half"], PPM, sel=~M.m()["frame"])
    dout = ndi.distance_transform_edt(~W) / PPM
    tt = (A - p["P0"][0]) / max(p["P1"][0] - p["P0"][0], 1e-6)
    up = np.nan_to_num(Bb, nan=-9) > p["P0"][1] + tt * (p["P1"][1] - p["P0"][1])
    cdist = np.minimum(np.hypot(A - p["P0"][0], Bb - p["P0"][1]), np.hypot(A - p["P1"][0], Bb - p["P1"][1]))
    LB = ~W & ok & (((dout < LASH_W) & up) | ((dout < CORNER_W) & (np.nan_to_num(cdist, nan=9) < CORNER_R)))
    L0im = p["L0im"]
    old_lash = (L0im == BLACK) & ~W & zone
    lb_, k_ = ndi.label(old_lash)
    if k_:
        near = ndi.binary_dilation(W, iterations=int(0.35 * PPM))
        keep = np.unique(lb_[near & old_lash]); keep = keep[keep > 0]
        old_lash = np.isin(lb_, keep)                  # the lash piece(s) touching the eye, not the brow / hair
    wl = (L0im == WHITE) & ~W & up & (dout < UP_REACH)
    T = old_lash | wl | LB
    T = ndi.binary_closing(T, iterations=int(0.06 * PPM)) & ~W
    T = ndi.binary_fill_holes(T | W) & ~W
    lb_, k_ = ndi.label(T)
    if k_ > 1:
        T = lb_ == 1 + int(np.argmax(ndi.sum(T, lb_, range(1, k_ + 1))))
    T = (smooth_mask(T | W, LASH_SIG) & ~W) if T.any() else T
    T = ndi.binary_opening(T, iterations=1)
    s_lash = np.maximum(hmap.sdf_of(T, PPM, 1.5), -s_open)          # never inside the opening
    inb = M.box == bid
    allow = inb & np.isin(M.L, [SKIN, BLACK, WHITE])
    M.outlab[:] = SKIN
    M.cut_img(f"{who}_{side}_lash", pr, s_lash, allow, BLACK, allow & (M.L == BLACK) & ~inside_open(M, pr, s_open), tol=0.10)
    LB = T
    # 4 white left outside the opening (faces the front map does not see: lid undersides at the corners, try 3 front
    # render showed white specks under the lash): by the centroid's place in the map, black inside the lash, else skin
    Cf = M.C(); px, py, _ = pr.pix(Cf)
    q = np.flatnonzero((M.box == bid) & (M.L == WHITE) & ~M.fixed())
    inb = (px[q] > 1) & (py[q] > 1) & (px[q] < pr.W - 2) & (py[q] < pr.W - 2); q = q[inb]
    so = ndi.map_coordinates(s_open, [py[q], px[q]], order=1, mode="nearest")
    sl = ndi.map_coordinates(s_lash, [py[q], px[q]], order=1, mode="nearest")
    out_ = q[so > 0.03]
    M.L[out_] = np.where(sl[so > 0.03] < 0, BLACK, SKIN)
    LOG.setdefault(f"white_outside_fix_{who}_{side}", int(len(out_)))
    M.outlab[:] = SKIN
    LOG[f"eye_{who}_{side}"] = dict(open_mm2=round(float(W.sum()) / PPM ** 2, 3), lash_band_img_mm2=round(float(LB.sum()) / PPM ** 2, 3))


# ---------------------------------------------------------------------------------------------------------- brows
BROW_SIG = 0.10
BROW_OPEN = 0.06   # mm: opening radius first (drops the 1-2 px crest teeth); sigma 0.2 rounded the L head away (0.50 mm2)


def brow_cut(M, side, bid):
    """brow = the sculpted pad of l1_clay.brow_pad (j2 crease min-cut on the relief), outline smoothed BROW_SIG mm along
    its arc: black inside, black outside it in the brow zone (pad + 0.3 mm, no hair, above the lash) -> skin"""
    who = M.who
    pr, d, inf = C1.brow_pad(M.zc(), M.m(), who, side, M.L, Ls=M.L0[M.parent])
    pad = d["pad"]
    pad_o = ndi.binary_opening(pad, iterations=max(1, int(round(BROW_OPEN * PPM))))
    T = smooth_mask(pad_o, BROW_SIG) & pr.ok & ~d["occ"]
    zone = ndi.binary_dilation(pad, iterations=int(0.6 * PPM)) & ~ndi.binary_dilation(d["hair"], iterations=int(0.1 * PPM)) & \
        (np.nan_to_num(d["B"], nan=0) > 1.0) & pr.ok & ~d["occ"]
    f = M.faces_in(pr, zone, deep=0.8)
    M.box[f & (M.box == 0)] = bid; M.kind[f & (M.kind == 0)] = 1 if side == "R" else 2
    allow = f & np.isin(M.L, [SKIN, BLACK])
    M.outlab[:] = SKIN
    M.cut_img(f"{who}_brow_{side}", pr, hmap.sdf_of(T, PPM, 1.5), allow, BLACK, allow & (M.L == BLACK), tol=0.10, deep=0.8)
    LOG[f"brow_{who}_{side}"] = dict(pad_img_mm2=round(float(pad.sum()) / PPM ** 2, 3), target_img_mm2=round(float(T.sum()) / PPM ** 2, 3), **inf)
def brow_zones(M):
    """kind 1 / 2 = faces in the l1 brow pad + 0.25 mm (the brow, never the hair) for k15.fix_tail"""
    for side, k in (("R", 1), ("L", 2)):
        pr, d, inf = C1.brow_pad(M.zc(), M.m(), M.who, side, M.L)
        zone = ndi.binary_dilation(d["pad"], iterations=int(0.25 * PPM)) & pr.ok
        f = M.faces_in(pr, zone, deep=0.8)
        M.kind[f & (M.kind == 0)] = k


def run(who):
    LOG.clear()
    M = MeshL(who)
    nf0 = len(M.F); L0 = M.L.copy()
    P, r = plan_irises(M)
    for i, s in enumerate(("R", "L")):
        eye_cut(M, s, P[s], r, 10 + i)
    if who == "bride":
        k15.WHO = "bride"; k15.LOG = LOG
        # brows: the crease min-cut pad itself (reaches the crest end where the foot ring closes); k15.fix_tail (r1k3)
        # REPLACED: on the r1j whole pad it found no crest on R and a 0.137 mm stub on L that the clay check called
        # half overpaint (L tail: uncoloured 0.211 -> 0.205, overpaint 0.325 -> 0.216 mm2)
        brow_cut(M, "R", 20); brow_cut(M, "L", 21)
        k15.fix_nath(M)
        # k15.fix_corner (r1k3) DROPPED in r1l: with the lash band round the sculpted corner it left a detached
        # 0.1 mm2 black blob 0.3 mm past the corner (l1 view, try 1)
    import k7_cut as k7
    M.L, isl = k7.clean_islands(M.V, M.F, M.L, (M.box > 0) & ~M.fixed())
    LOG["islands"] = isl
    z = M.z
    newV = M.V[M.nv0:]
    vpart = np.concatenate([z["v"], hc.r1e.to_part(newV, who).astype(z["v"].dtype)])
    np.savez(kc.WORK / f"{who}_{OUT}.npz", v=vpart, f=M.F.astype(z["f"].dtype), l=M.L.astype(z["l"].dtype), cap=M.cap)
    np.save(kc.WORK / f"{who}_{OUT}_parent.npy", M.parent); np.save(kc.WORK / f"{who}_{OUT}_box.npy", M.box)
    np.savez(kc.WORK / f"{who}_{OUT}_masks.npz", eye=M.m0["eye"][M.parent], frame=M.m0["frame"][M.parent],
             protect=M.m0["protect"][M.parent] if "protect" in M.m0 else M.m0["eye"][M.parent])
    LOG.update(faces=[nf0, len(M.F)], verts=[M.nv0, len(M.V)])
    json.dump(LOG, open(kc.WORK / f"l2_{who}_{OUT}.json", "w"), indent=1, default=float)
    log("saved", who, LOG["faces"], LOG["verts"])


if __name__ == "__main__":
    for w in sys.argv[1:] or ["bride", "groom"]:
        run(w)
