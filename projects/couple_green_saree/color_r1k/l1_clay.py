"""r1l check: UNCOLOURED CLAY = sculpt that says brow / lid / eyeball but carries the wrong colour, per feature, mm2
(front orthographic height map in the face frame, hmap.Proj, glasses frame hidden; the masks come from the CLAY only):
  brow pad   = relief (H - thin-plate base, s_brows2 recipe) > t0 = max(0.05, 0.12 x plateau), the component(s) on the
               brow (+ the crest pieces touching it); uncoloured = pad (eroded TOL) labelled skin; overpaint = black
               outside the pad (grown TOL) in the brow box (eye lash, hair, frame excluded)
  eye opening= watershed of the crease map (concavity) from the iris centre vs a ring outside the lids: the eyeball
               opening ends on the lid crease; skin_in_open = skin inside (eroded TOL); white_on_lid = white outside
               (grown TOL); lid_gap = upper opening contour with no black within LASH_REACH outside (mm of contour);
               corner gap = distance from each opening corner to the nearest black (mm)
  iris       = black inside the opening, the piece at the iris centre: visible area, equivalent radius, centroid vs the
               opening centre (gaze, in opening half-widths)
  brow stats = painted brow (black on the pad side) length / area / mean width, and the pad's own (j2.stats).
usage: l1_clay.py who npz tag [--zoom]  -> check/clay_<who>_<tag>.json, work/clay_<who>_<tag>.npz (masks at PPM)."""
import sys, json, argparse
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
sys.path.insert(0, '.')
import k_common as kc
from k_common import hc
hmap = hc.hmap; relief = hc.relief
PPM = 60
TOL = 0.04          # mm: edge tolerance (one triangle row at 0.035 mm median edge)
LASH_REACH = 0.08
GUARD = 0.25
CORNER_GROW = 0.6
LID_T = float(__import__('os').environ.get('LID_T', 0.03))   # mm outside the opening where the lash must start
SKIN, BLACK, WHITE = 0, 1, 2
CHK = kc.K / "check"; CHK.mkdir(exist_ok=True)


def proj(z, who, a0, b0, half, ppm, sel=None):
    o, eu, ev, en, _ = hc.frame(who)
    return hmap.Proj(z["V"], z["f"].astype(np.int64), o + a0 * eu + b0 * ev, en, ev, half, ppm, sel)


def img_ab(who, pr):
    o, eu, ev, en, _ = hc.frame(who)
    return np.where(pr.ok, (pr.P - o) @ eu, np.nan), np.where(pr.ok, (pr.P - o) @ ev, np.nan)


def biharm_lo(H, Mk, f=3):
    """thin-plate base at 1/f resolution (inpaint_biharmonic is slow at full res), upsampled"""
    h, w = H.shape
    Hs = cv2.resize(relief.fill_nan(H).astype(np.float32), (w // f, h // f), interpolation=cv2.INTER_AREA)
    Ms = cv2.resize(Mk.astype(np.uint8), (w // f, h // f), interpolation=cv2.INTER_NEAREST) > 0
    Ms = ndi.binary_dilation(Ms, iterations=1)
    bs = hmap.biharm(Hs, Ms)
    return cv2.resize(bs.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)


def stats(B, ppm):
    ys, xs = np.nonzero(B)
    if len(xs) < 10:
        return dict(length_mm=0, area_mm2=0, mean_width_mm=0, max_width_mm=0)
    Pt = np.c_[xs, ys].astype(float); mu = Pt.mean(0); U = np.linalg.svd(Pt - mu, full_matrices=False)[2]
    t = (Pt - mu) @ U[0]; ln = (t.max() - t.min()) / ppm; perp = (Pt - mu) @ U[1]
    nb = max(4, int(ln / 0.25)); s = (t - t.min()) / max(t.max() - t.min(), 1e-9); bins = np.minimum((s * nb).astype(int), nb - 1)
    wp = [float((perp[bins == i].max() - perp[bins == i].min()) / ppm) if (bins == i).sum() > 3 else 0.0 for i in range(nb)]
    area = B.sum() / ppm ** 2
    return dict(length_mm=round(float(ln), 2), area_mm2=round(float(area), 3), mean_width_mm=round(float(area / max(ln, 1e-6)), 3),
                max_width_mm=round(max(wp), 3))


def px2_(ppm):
    return 1.0 / ppm ** 2


def largest(M):
    lb, k = ndi.label(M)
    if k == 0:
        return M
    return lb == 1 + int(np.argmax(ndi.sum(M, lb, range(1, k + 1))))


def eye_geo(who):
    d = json.load(open(kc.WORK / f"eyes_{who}.json"))
    return {s: dict(c=np.array(v["iris_centre_ab"]), corners=sorted(v["corners_a"])) for s, v in d.items()}


def brow_pad(z, m, who, side, L, ppm=PPM, Ls=None):
    """-> pr, pad mask, painted-brow mask, box, info.  Sculpt only (the paint is used for the seed position only)."""
    s = -1 if side == "R" else 1
    a, b, h = kc.fabh(who, z)
    box = (s * a > 0.8) & (s * a < 8.0) & (b > 0.6) & (b < 4.6) & (h > -4) & ~m["frame"] & ~m["eye"]
    Ls = L if Ls is None else Ls             # seed labels (r1j, through the face parent): same camera and core for r1j / r1l
    seed = box & (Ls == BLACK)
    a0, b0 = float(np.median(a[seed])), float(np.median(b[seed]))
    half = 4.4
    pr = proj(z, who, a0, b0, half, ppm, sel=~m["frame"])
    ok = pr.ok; fid = np.maximum(pr.ids, 0)
    Lim = np.where(ok, L[fid], -1)
    A, Bb = img_ab(who, pr)
    boxim = ok & (s * A > 0.8) & (s * A < 8.0) & (Bb > 0.6) & (Bb < 4.6) & ~m["eye"][fid]
    H = np.where(ok, pr.H, np.nan)
    Lsim = np.where(ok, Ls[fid], -1)
    blk = boxim & (Lsim == BLACK)
    # thin-plate base under (black + 0.7 mm), relief, then the j2 crease min-cut: core = relief > 0.45 x plateau (the
    # pad top, the component on the paint), outer marker = core + OUTER mm / hair / eye / background; the pad ends on
    # the foot crease ridge between them (sculpt only; the paint picks the component, never the edge)
    Mk = ndi.binary_dilation(blk, iterations=int(0.7 * ppm)) & ok
    base = biharm_lo(H, Mk)
    rel = H - base
    core0 = largest(blk & (np.nan_to_num(rel, nan=-9) > 0.02))
    pl = float(np.nanpercentile(rel[ndi.binary_erosion(core0, iterations=int(0.2 * ppm)) if core0.sum() > 400 else core0], 60))
    t0 = max(0.05, 0.12 * pl)
    Hf = relief.fill_nan(H)
    cr = hmap.crease(Hf, ppm, 0.04)
    cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 10).astype(np.float32), (0, 0), 1.5)
    up = boxim & (np.nan_to_num(rel, nan=-9) > 0.45 * pl) & (cr < 1.0)
    lb, k = ndi.label(up)
    hit = np.unique(lb[blk & up]); hit = hit[hit > 0]
    sz = ndi.sum(blk & up, lb, hit) if len(hit) else []
    hit = [h_ for h_, n_ in zip(hit, sz) if n_ * px2_(ppm) > 0.02]
    core = ndi.binary_opening(np.isin(lb, hit), iterations=max(1, int(0.05 * ppm)))
    # the brow = the core piece nearest the paint's median point (+ pieces within 0.4 mm of it); hair locks drop out
    lbc, kc_ = ndi.label(core)
    if kc_ > 1:
        dmed = (A - a0) ** 2 + (Bb - b0) ** 2
        cy, cx = np.unravel_index(np.nanargmin(np.where(core, dmed, np.nan)), core.shape)
        main = lbc == lbc[cy, cx]
        near = ndi.binary_dilation(main, iterations=int(0.4 * ppm))
        keep = np.unique(lbc[near & core]); keep = keep[keep > 0]
        core = np.isin(lbc, keep)
    hair0 = boxim & (Lsim == BLACK) & ~ndi.binary_dilation(blk & up, iterations=int(1.2 * ppm))
    mk = np.zeros(H.shape, np.int32)
    out_m = ~ndi.binary_dilation(core, iterations=int(0.45 * ppm)) | ~ok | ~boxim | hair0
    mk[out_m] = 1; mk[core & ~out_m] = 2
    pad = ndi.binary_fill_holes(watershed(cr, mk) == 2)
    # hair (black far above the pad) never counts as overpaint
    hair = boxim & (Lim == BLACK) & ~ndi.binary_dilation(pad, iterations=int(0.6 * ppm))
    painted = largest(boxim & (Lim == BLACK) & ndi.binary_dilation(pad, iterations=int(0.3 * ppm)))   # CURRENT paint
    # pixels where the glasses frame stands in front (groom): not seen from the front, not counted
    occ = np.zeros(H.shape, bool)
    if m["frame"].any():
        pf = proj(z, who, a0, b0, half, ppm)
        occ = pf.ok & m["frame"][np.maximum(pf.ids, 0)]
        occ = ndi.binary_dilation(occ, iterations=2)
    return pr, dict(pad=pad, occ=occ, painted=painted, box=boxim, hair=hair, Lim=Lim, rel=rel, H=H, A=A, B=Bb), \
        dict(c_ab=[round(a0, 3), round(b0, 3)], plateau=round(pl, 3), t0=round(t0, 3))


def eye_open(z, m, who, side, L, eg, ppm=PPM, Ls=None, D_force=None):
    c = eg[side]["c"]; ca = eg[side]["corners"]
    a0 = 0.5 * (ca[0] + ca[1]); half = 2.6
    pr = proj(z, who, a0, c[1] + 0.2, half, ppm, sel=~m["frame"])
    ok = pr.ok; fid = np.maximum(pr.ids, 0)
    Lim = np.where(ok, L[fid], -1)
    A, Bb = img_ab(who, pr)
    H = relief.fill_nan(np.where(ok, pr.H, np.nan))
    cr = hmap.crease(H, ppm, 0.03)
    cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), -10, 20).astype(np.float32), (0, 0), 1.0)
    ra = 0.5 * (ca[1] - ca[0]) + 0.45; rb = 1.35
    ell = ((A - a0) / ra) ** 2 + ((Bb - c[1]) / rb) ** 2
    # the eyeball opening = the recessed almond between the two raised lid arcs, ending on the concave junction crease:
    # watershed of the crease map; inner marker = iris centre + the recessed pieces (relief < 0 vs gaussian 0.5 mm)
    # inside the ring the lids make; outer marker = outside the lid ellipse + the lid arcs (relief > LID_T) away from the
    # iris dome (> 0.9 mm from the iris centre)
    relg = H - cv2.GaussianBlur(H.astype(np.float32), (0, 0), 0.5 * ppm)
    dc = np.nan_to_num((A - c[0]) ** 2 + (Bb - c[1]) ** 2, nan=99)
    ellv = np.nan_to_num(ell, nan=9)
    ring = ndi.binary_closing(np.pad(relg > 0.01, 12), iterations=12)[12:-12, 12:-12]
    hole = ndi.binary_fill_holes(ring) & ~ring & (ellv < 1.0)
    hole = ndi.binary_erosion(hole, iterations=2)
    mk = np.zeros(H.shape, np.int32)
    mk[(ellv > 1.0) | ~ok | ((relg > LID_T) & (dc > 0.9 ** 2))] = 1
    mk[((dc < 0.2 ** 2) | hole) & (mk == 0)] = 2
    W = watershed(cr, mk) == 2
    thr = LID_T
    W = ndi.binary_fill_holes(W)
    # out to the crest of the concave ring (the junction line), max 0.05 mm
    grow = ndi.binary_dilation(W, iterations=int(0.05 * ppm)) & (cr > 0)
    W = largest(ndi.binary_opening(W | grow, iterations=2))
    # guard: never more than GUARD mm from the r1j eye (white + iris, seed labels): the groom L watershed leaked onto
    # the lower lid through a weak junction crease (r1l try 1: opening 4.0 mm2 vs 1.8 R)
    Ls = L if Ls is None else Ls
    Lsim = np.where(ok, Ls[fid], -1)
    eye0 = ((Lsim == WHITE) | ((Lsim == BLACK) & (np.nan_to_num(ell, nan=9) < 0.6))) & (np.nan_to_num(ell, nan=9) < 1.0)
    eye0 = ndi.binary_fill_holes(ndi.binary_closing(eye0, iterations=3))
    W = largest(W & ndi.binary_dilation(eye0, iterations=int(GUARD * ppm)))
    # almond prior on the LOWER contour: no deeper below the corner line than an ellipse through both corners whose
    # depth = the opening's own depth in its middle 50 % (+ 0.06 mm); stops leaks onto the lower lid near a corner
    ys, xs = np.nonzero(W); aa = A[ys, xs]; bb = Bb[ys, xs]
    i0, i1 = int(np.argmin(aa)), int(np.argmax(aa))
    P0 = np.array([aa[i0], bb[i0]]); P1 = np.array([aa[i1], bb[i1]])
    am, hw = 0.5 * (P0[0] + P1[0]), 0.5 * (P1[0] - P0[0])
    bl = lambda x: P0[1] + (x - P0[0]) / max(P1[0] - P0[0], 1e-6) * (P1[1] - P0[1])
    depth = bl(aa) - bb
    mid = np.abs(aa - am) < 0.5 * hw
    cols = {}
    for x_, d_, m_ in zip(xs[mid], depth[mid], mid[mid]):
        cols[x_] = max(cols.get(x_, -9), d_)
    D = float(np.median(list(cols.values()))) if cols else 0.6
    D_own = D
    if D_force is not None:
        D = min(D, D_force)
    u = np.clip((np.nan_to_num(A, nan=0) - am) / max(hw, 1e-6), -1, 1)
    floor = bl(np.nan_to_num(A, nan=0)) - (D * np.sqrt(1 - u ** 2) + 0.06)
    W = largest(W & (np.nan_to_num(Bb, nan=-9) >= floor))
    # corners: the watershed closes where both lid arcs' markers meet, short of the sculpted corner (groom R outer
    # corner ~0.5 mm short in try 3): grow W along a only past its corners, through recessed pixels (relief < 0 vs the
    # gaussian 0.5 mm base) inside the r1j-eye guard, max CORNER_GROW mm
    ys, xs = np.nonzero(W); aa = A[ys, xs]
    a_lo, a_hi = aa.min(), aa.max()
    guard = ndi.binary_dilation(eye0, iterations=int(GUARD * ppm))
    allowed = (relg < 0.0) & guard & ((np.nan_to_num(A, nan=0) < a_lo) | (np.nan_to_num(A, nan=0) > a_hi))
    # only along the eye's axis (the line through the two extreme points, +- 0.13 mm): try 4 grew white spikes down
    # the lower-lid crease at the corners
    i0, i1 = int(np.argmin(aa)), int(np.argmax(aa))
    Q0 = np.array([aa[i0], Bb[ys[i0], xs[i0]]]); Q1 = np.array([aa[i1], Bb[ys[i1], xs[i1]]])
    blq = Q0[1] + (np.nan_to_num(A, nan=0) - Q0[0]) / max(Q1[0] - Q0[0], 1e-6) * (Q1[1] - Q0[1])
    allowed &= np.abs(np.nan_to_num(Bb, nan=-9) - blq) < 0.13
    G = W.copy()
    for _ in range(int(CORNER_GROW * ppm)):
        G2 = G | (ndi.binary_dilation(G) & allowed)
        if (G2 == G).all():
            break
        G = G2
    W = ndi.binary_opening(G, iterations=3) | W
    inf = dict(thr=thr, D_own=round(D_own, 3), D_used=round(D, 3), corner_grow_mm2=round(float((W & ~G).sum() + (G & ~W).sum()) / ppm ** 2, 3))
    return pr, dict(open=W, Lim=Lim, A=A, B=Bb, H=H, cr=cr), dict(c_ab=np.round(c, 3).tolist(), a0=round(a0, 3), **inf)


def shared_depth(z, m, who, L, eg, Ls=None):
    """lower-lid depth shared by both eyes of a person = the shallower of the two (where one eye's lower junction crease
    is weak, the watershed runs onto the lower lid: groom L, opening 2.9 vs 1.8 mm2 R)"""
    return min(eye_open(z, m, who, s, L, eg, Ls=Ls)[2]["D_own"] for s in ("R", "L"))


def run(who, z, m, tag, keep=True, Ls=None):
    L = z["l"]; eg = eye_geo(who)
    Dsh = shared_depth(z, m, who, L, eg, Ls)
    out = {}; maps = {}
    tol = max(1, int(round(TOL * PPM)))
    px2 = 1.0 / PPM ** 2
    for side in ("R", "L"):
        pr, d, inf = brow_pad(z, m, who, side, L, Ls=Ls)
        pad, Lim = d["pad"], d["Lim"]
        unc = ndi.binary_erosion(pad, iterations=tol) & (Lim == SKIN) & ~d["occ"]
        over = d["box"] & (Lim == BLACK) & ~ndi.binary_dilation(pad, iterations=tol) & ~d["hair"] & ~d["occ"]
        # the eye lash / its flick are not brow overpaint
        over &= np.nan_to_num(d["B"], nan=0) > 1.0
        out[f"brow_{side}"] = dict(**inf, uncoloured_mm2=round(float(unc.sum() * px2), 3),
                                   overpaint_mm2=round(float(over.sum() * px2), 3),
                                   pad=stats(pad, PPM), painted=stats(d["painted"], PPM),
                                   pad_painted_frac=round(float((pad & (Lim == BLACK)).sum() / max(pad.sum(), 1)), 3))
        if keep:
            maps[f"brow_{side}"] = dict(pr=pr, unc=unc, over=over, sculpt=pad, Lim=np.where(d["occ"], 9, Lim), H=d["H"], rel=d["rel"])
        pr, d, inf = eye_open(z, m, who, side, L, eg, Ls=Ls, D_force=Dsh)
        W, Lim, A, Bb = d["open"], d["Lim"], d["A"], d["B"]
        Wi = ndi.binary_erosion(W, iterations=tol); Wo = ndi.binary_dilation(W, iterations=tol)
        skin_in = Wi & (Lim == SKIN)
        white_out = ~Wo & (Lim == WHITE)
        # corners = the opening's extreme points along a
        ys, xs = np.nonzero(W); aa = A[ys, xs]
        i0, i1 = int(np.argmin(aa)), int(np.argmax(aa))
        blk = Lim == BLACK
        dist_blk = ndi.distance_transform_edt(~blk) / PPM
        corner_gap = [round(float(dist_blk[ys[i], xs[i]]), 3) for i in (i0, i1)]
        # upper lid contour: boundary pixels of W above the corner line
        bd = W & ~ndi.binary_erosion(W)
        by, bx = np.nonzero(bd)
        pa = np.array([A[ys[i0], xs[i0]], Bb[ys[i0], xs[i0]]]); pb = np.array([A[ys[i1], xs[i1]], Bb[ys[i1], xs[i1]]])
        tline = (A[by, bx] - pa[0]) / max(pb[0] - pa[0], 1e-6)
        upper = Bb[by, bx] > pa[1] + tline * (pb[1] - pa[1]) + 0.02
        # black within LASH_REACH outside the contour (or on it)
        near_out = ndi.binary_dilation(blk & ~Wi, iterations=max(1, int(round(LASH_REACH * PPM))))
        gap = upper & ~near_out[by, bx]
        gapm = np.zeros(W.shape, bool); gapm[by[gap], bx[gap]] = True
        lid_gap_mm = float(gap.sum()) / PPM
        upper_mm = float(upper.sum()) / PPM
        # iris = black inside the opening, the piece at the iris centre
        c = eg[side]["c"]
        ib = Wi & blk
        lb, k = ndi.label(ib)
        cy, cx = np.unravel_index(np.nanargmin((A - c[0]) ** 2 + (Bb - c[1]) ** 2), A.shape)
        dist_c = ndi.distance_transform_edt(lb == 0, return_indices=True)[1]
        lab_c = lb[dist_c[0][cy, cx], dist_c[1][cy, cx]] if k else 0
        iris = lb == lab_c if lab_c else np.zeros_like(W)
        iy, ix = np.nonzero(iris)
        oc = np.array([A[ys, xs].mean(), Bb[ys, xs].mean()]); hw = 0.5 * (A[ys, xs].max() - A[ys, xs].min())
        ic = np.array([A[iy, ix].mean(), Bb[iy, ix].mean()]) if len(iy) else oc
        # radius from the iris piece's outline away from the lids: robust = max distance from its centroid of points
        # on the lower half (the lids clip the top); fall back to equivalent radius
        r_eq = float(np.sqrt(iris.sum() * px2 / np.pi))
        if len(iy):
            dd = np.hypot(A[iy, ix] - ic[0], Bb[iy, ix] - ic[1])
            r_fit = float(np.percentile(dd, 99))
        else:
            r_fit = 0.0
        out[f"eye_{side}"] = dict(**inf, opening_mm2=round(float(W.sum() * px2), 3),
                                  opening_w_mm=round(float(2 * hw), 3),
                                  skin_in_opening_mm2=round(float(skin_in.sum() * px2), 3),
                                  white_on_lid_mm2=round(float(white_out.sum() * px2), 3),
                                  lid_gap_mm=round(lid_gap_mm, 3), upper_lid_mm=round(upper_mm, 3),
                                  corner_gap_mm=corner_gap,
                                  iris_visible_mm2=round(float(iris.sum() * px2), 3), iris_r_eq_mm=round(r_eq, 3),
                                  iris_r_fit_mm=round(r_fit, 3),
                                  gaze=[round(float((ic[0] - oc[0]) / hw), 3), round(float((ic[1] - oc[1]) / hw), 3)],
                                  white_mm2=round(float((W & (Lim == WHITE)).sum() * px2), 3))
        if keep:
            maps[f"eye_{side}"] = dict(pr=pr, unc=skin_in | gapm, over=white_out, sculpt=W, Lim=Lim, H=d["H"], iris=iris)
    tot = dict(uncoloured_mm2=round(sum(v.get("uncoloured_mm2", 0) + v.get("skin_in_opening_mm2", 0) for v in out.values()), 3),
               overpaint_mm2=round(sum(v.get("overpaint_mm2", 0) + v.get("white_on_lid_mm2", 0) for v in out.values()), 3),
               lid_gap_mm=round(sum(v.get("lid_gap_mm", 0) for v in out.values() if "lid_gap_mm" in v), 3))
    bl, br = out["brow_L"]["painted"], out["brow_R"]["painted"]
    el, er = out["eye_L"], out["eye_R"]
    tot["brow_LR"] = {k: round(bl[k] / max(br[k], 1e-6), 3) for k in ("length_mm", "area_mm2", "mean_width_mm")}
    tot["pad_LR"] = {k: round(out["brow_L"]["pad"][k] / max(out["brow_R"]["pad"][k], 1e-6), 3) for k in ("length_mm", "area_mm2", "mean_width_mm")}
    tot["iris_area_L_over_R"] = round(el["iris_visible_mm2"] / max(er["iris_visible_mm2"], 1e-6), 3)
    out["total"] = tot
    json.dump(out, open(CHK / f"clay_{who}_{tag}.json", "w"), indent=1)
    return out, maps


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("who"); ap.add_argument("npz"); ap.add_argument("tag")
    a = ap.parse_args()
    z = hc.load(a.who, a.npz)
    m = kc.masks(a.who, z) if len(z["f"]) == len(kc.load_final(a.who)["f"]) else None
    if m is None:
        mm = np.load(str(a.npz).replace(".npz", "_masks.npz")); m = {k: mm[k] for k in mm.files}
    Ls = None
    par = str(a.npz).replace(".npz", "_parent.npy")
    if __import__("os").path.exists(par):
        Ls = kc.load_final(a.who)["l"][np.load(par)]
    out, maps = run(a.who, z, m, a.tag, keep=True, Ls=Ls)
    np.savez_compressed(kc.WORK / f"clay_{a.who}_{a.tag}.npz",
                        **{f"{f}_{k}": v[k] for f, v in maps.items() for k in ("unc", "over", "sculpt", "Lim", "H")})
    print(json.dumps(out, indent=None)[:3000])
