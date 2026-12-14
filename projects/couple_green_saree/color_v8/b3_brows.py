"""color_v8 b3 (stage 2, coordinator 05:10): her brows = the hybD SHAPE (color_v8x m4 art-SDF capped 0.40 mm -> m9 curve
network: brows IoU 0.60 -> 0.87, tails reach the art) drawn as a clean DESIGNED STROKE (hybD's own edge is feathered and
notched on the lower side; thin brows lost ~30 % of their black wall as printed).  Per brow, in the brow plane (height
map along the brow normal, PPM px/mm):
  target T   = black brow faces of the hybD head crop, rasterised by rays (same plane);
  centreline = the longest path of skeleton(T), resampled every 0.01 mm and smoothed (SIGC mm), each end extended by
               its half width so the stroke reaches T's tips;
  half width = EDT(T) on the centreline, smoothed (SIGW mm), clamped >= WMIN/2 except the last TAPER mm of the TAIL
               (outer end), which tapers linearly to RTIP; the inner end keeps a round cap;
  stroke     = union of discs along the centreline (its SDF in mm), sampled at every visible vertex, cut conformingly
               (face_trace.cut_split, tmin 0.02, new vertices s = 0): inside -> black + protect; the old brow paint
               (black of this brow, not hair, not eye) outside the stroke -> skin.
usage: b3_brows.py in.npz target_crop.npz out.npz   -> work/b3s.json, renders/b3s_bride_<side>.png
       B3_MODE=outline b3_brows.py ...  (b4: hybD outline, smoothed edge + min-width spine) -> work/b3o.json, renders/b3o_*"""
import sys, json
from pathlib import Path
H0 = Path(__file__).resolve().parent
sys.path.insert(0, str(H0))
import numpy as np, v8
import cv2, trimesh
from scipy import ndimage as ndi
from scipy.ndimage import map_coordinates
from skimage.morphology import skeletonize
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from face_trace import cut_split

PPM, SIGC, SIGW, WMIN, TAPER, RTIP, VIS = 50, 0.30, 0.35, 0.50, 0.50, 0.08, 0.50
import os
MODE = os.environ.get("B3_MODE", "stroke"); SIGO, KU = 0.06, 0.03     # b4 = B3_MODE=outline (see below)
WMIN = float(os.environ.get("B3_WMIN", WMIN))      # trade-off probe only (coordinator rule: 0.50)
z = dict(np.load(sys.argv[1])); T = np.load(sys.argv[2]); OUT = sys.argv[3]
who, pid = "bride", 1
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent",) if k in z]
TV = T["v"].astype(np.float64); TF = T["f"].astype(np.int64); TL = T["l"].astype(np.int64)
h = v8.heads()[who]; o = np.asarray(h["origin"]); R = np.asarray(h["right"]); U = np.asarray(h["up"]); N = np.asarray(h["normal"])
D = h["interocular_mm"]
rep = {}


def fnorm(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a[:, None], 1e-12), a / 2


def raster(Vx, Fx, sel, cb, ea, eb, nb, HA, HB):
    W_, H_ = int(2 * HA * PPM), int(2 * HB * PPM)
    A, B = np.meshgrid((np.arange(W_) + 0.5) / PPM - HA, HB - (np.arange(H_) + 0.5) / PPM)
    sub = np.flatnonzero(sel); tm = trimesh.Trimesh(Vx, Fx[sub], process=False)
    org = cb + A.ravel()[:, None] * ea + B.ravel()[:, None] * eb + nb * 6
    loc, ri, ti = tm.ray.intersects_location(org, np.tile(-nb, (len(org), 1)), multiple_hits=False)
    Hm = np.full(len(org), np.nan); Hm[ri] = (loc - cb) @ nb
    Fid = np.full(len(org), -1); Fid[ri] = sub[ti]
    return A, B, Hm.reshape(H_, W_), Fid.reshape(H_, W_)


def longest_path(sk):
    pts = np.argwhere(sk); idx = -np.ones(sk.shape, np.int64); idx[tuple(pts.T)] = np.arange(len(pts))
    rows, cols, w = [], [], []
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            if di == 0 and dj == 0:
                continue
            q = pts + [di, dj]; ok = (q[:, 0] >= 0) & (q[:, 0] < sk.shape[0]) & (q[:, 1] >= 0) & (q[:, 1] < sk.shape[1])
            j = np.full(len(pts), -1); j[ok] = idx[q[ok, 0], q[ok, 1]]; m = j >= 0
            rows += list(np.flatnonzero(m)); cols += list(j[m]); w += [np.hypot(di, dj)] * int(m.sum())
    G = coo_matrix((w, (rows, cols)), shape=(len(pts),) * 2).tocsr()
    d0 = dijkstra(G, indices=0); d0[~np.isfinite(d0)] = -1; a = int(np.argmax(d0))
    da, pred = dijkstra(G, indices=a, return_predecessors=True); da[~np.isfinite(da)] = -1; b = int(np.argmax(da))
    path = [b]
    while path[-1] != a:
        path.append(pred[path[-1]])
    return pts[np.array(path)].astype(float)


for side, sgn in (("L", -1), ("R", 1)):
    c = V[F].mean(1); rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
    box = (per == pid) & (sgn * u > 0.3) & (sgn * u < 0.95 * D) & (v > 0.15 * D) & (v < 0.62 * D) & (n > -0.45 * D)
    old = box & (L == v8.BLACK)
    nrm, ar = fnorm(V, F)
    # target crop: same box in the head frame
    tc = TV[TF].mean(1); trel = tc - o; tu, tv, tn = trel @ R, trel @ U, trel @ N
    tbox = (sgn * tu > 0.3) & (sgn * tu < 0.95 * D) & (tv > 0.15 * D) & (tv < 0.62 * D) & (tn > -0.45 * D)
    tb = tbox & (TL == v8.BLACK)
    cb = (tc[tb] * fnorm(TV, TF)[1][tb, None]).sum(0) / fnorm(TV, TF)[1][tb].sum()
    nb = (fnorm(TV, TF)[0][tb] * fnorm(TV, TF)[1][tb, None]).sum(0); nb /= np.linalg.norm(nb)
    ea = R - nb * (R @ nb); ea /= np.linalg.norm(ea); eb = np.cross(nb, ea)
    if eb @ U < 0:
        eb = -eb
    HA, HB = 5.5, 3.0
    tnear = np.linalg.norm(tc - cb, axis=1) < 8
    A, B, THm, TFid = raster(TV, TF, tnear, cb, ea, eb, nb, HA, HB)
    tok = TFid >= 0
    Tm = tok & tb[np.maximum(TFid, 0)]
    lt, nt = ndi.label(Tm)
    if nt > 1:
        Tm = lt == (1 + int(np.argmax(ndi.sum(Tm, lt, range(1, nt + 1)))))
    Tm = ndi.binary_fill_holes(ndi.binary_closing(Tm, iterations=2))
    near = (np.linalg.norm(c - cb, axis=1) < 8) & (per == pid)
    _, _, Hm, Fid = raster(V, F, near, cb, ea, eb, nb, HA, HB)
    ok = Fid >= 0; fc = np.maximum(Fid, 0)
    oldm = ok & old[fc]
    lo_, no_ = ndi.label(oldm)
    if no_ > 1:     # the brow = the biggest black piece in the box (temple hair is not it)
        oldm = lo_ == (1 + int(np.argmax(ndi.sum(oldm, lo_, range(1, no_ + 1)))))
    # centreline + half widths from the target
    sk = skeletonize(Tm)
    P = longest_path(sk)
    edt = ndi.distance_transform_edt(Tm)
    if (A[tuple(P[0].astype(int))] * sgn) > (A[tuple(P[-1].astype(int))] * sgn):
        P = P[::-1]                               # inner (head) end first, tail (outer) end last
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.arange(0, seg[-1], 0.01 * PPM)
    Q = np.stack([np.interp(t, seg, P[:, i]) for i in range(2)], 1)
    rq = map_coordinates(edt, [Q[:, 0], Q[:, 1]], order=1) / PPM
    Qs = np.stack([ndi.gaussian_filter1d(Q[:, i], SIGC * PPM / (0.01 * PPM), mode="nearest") for i in range(2)], 1)
    rs = ndi.gaussian_filter1d(rq, SIGW / 0.01, mode="nearest")
    # extend both ends along their tangents by the local half width (the skeleton stops r short of the tips)
    def ext(Qe, k0, k1, r):
        d = Qe[k0] - Qe[k1]; d /= max(np.linalg.norm(d), 1e-9)
        nstep = int(max(r, 0.02) / 0.01)
        return np.array([Qe[k0] + d * (j + 1) * 0.01 * PPM for j in range(nstep)])
    head = ext(Qs, 0, min(20, len(Qs) - 1), rs[0])[::-1]
    tail = ext(Qs, -1, max(-21, -len(Qs)), rs[-1])
    Qa = np.vstack([head, Qs, tail])
    ra = np.r_[np.full(len(head), rs[0]), rs, np.full(len(tail), rs[-1])]
    sa = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Qa, axis=0), axis=1))] / PPM
    L_tot = sa[-1]
    ra = np.maximum(ra, WMIN / 2)
    tz = sa > L_tot - TAPER
    ra[tz] = WMIN / 2 + (RTIP - WMIN / 2) * (sa[tz] - (L_tot - TAPER)) / TAPER
    # head cap: shrink the extension radii so the inner end is a round cap of the inner half width
    hz = sa < sa[len(head)]
    ra[hz] = np.maximum(ra[len(head)] * np.sqrt(np.clip(1 - ((sa[len(head)] - sa[hz]) / max(sa[len(head)], 1e-9)) ** 2, 0, 1)), 0.02)
    # stroke SDF on the raster (mm)
    H_, W_ = Tm.shape
    ii, jj = np.mgrid[0:H_, 0:W_]
    lo_i, hi_i = Qa[:, 0].min() - 0.6 * PPM, Qa[:, 0].max() + 0.6 * PPM
    lo_j, hi_j = Qa[:, 1].min() - 0.6 * PPM, Qa[:, 1].max() + 0.6 * PPM
    bb = (ii >= lo_i) & (ii <= hi_i) & (jj >= lo_j) & (jj <= hi_j)
    qi, qj = ii[bb].astype(float), jj[bb].astype(float)
    best = np.full(len(qi), 1e9)
    for k in range(0, len(Qa), 2):
        best = np.minimum(best, np.hypot(qi - Qa[k, 0], qj - Qa[k, 1]) / PPM - ra[k])
    sdf = np.full((H_, W_), 9.0); sdf[bb] = best
    if MODE == "outline":
        # b4: the hybD OUTLINE itself with a smoothed edge (Gaussian on its signed distance, SIGO mm), smooth-unioned
        # (KU mm) with a spine of constant width WMIN (tail taper and head cap kept) so no part is narrower than WMIN
        rsp = np.minimum(ra, WMIN / 2)
        best2 = np.full(len(qi), 1e9)
        for k in range(0, len(Qa), 2):
            best2 = np.minimum(best2, np.hypot(qi - Qa[k, 0], qj - Qa[k, 1]) / PPM - rsp[k])
        spine = np.full((H_, W_), 9.0); spine[bb] = best2
        sdT = (ndi.distance_transform_edt(~Tm) - ndi.distance_transform_edt(Tm)) / PPM
        sdT = ndi.gaussian_filter(sdT, SIGO * PPM)
        sdf = -KU * np.logaddexp(-sdT / KU, -spine / KU)
    stroke = sdf < 0
    # per-vertex field on the working mesh
    vs = np.unique(F[near]); q = V[vs] - cb
    qa, qb, qh = q @ ea, q @ eb, q @ nb
    pi_, pj_ = (HB - qb) * PPM - 0.5, (qa + HA) * PPM - 0.5
    inside = (pi_ >= 0) & (pi_ < H_ - 1) & (pj_ >= 0) & (pj_ < W_ - 1)
    hv = np.full(len(vs), np.nan); hv[inside] = Hm[np.round(pi_[inside]).astype(int), np.round(pj_[inside]).astype(int)]
    vis = inside & (np.abs(qh - hv) < VIS)
    sv = map_coordinates(sdf, [pi_, pj_], order=1, mode="nearest")
    vis &= sv < 1.0
    s = np.full(len(V), np.nan); s[vs[vis]] = sv[vis]
    V, F, outa, ncut = cut_split(V, F, s, [L, per, prot] + [z[k].astype(np.int64) for k in akeys], tmin=0.02)
    L, per, prot = outa[0], outa[1].astype(np.int64), outa[2].astype(bool)
    for k, arr in zip(akeys, outa[3:]):
        z[k] = arr
    s = np.concatenate([s, np.zeros(len(V) - len(s))])
    sf = np.where(np.isfinite(s[F]).all(1), s[F].mean(1), np.nan)
    c = V[F].mean(1); rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
    nrm, ar = fnorm(V, F)
    box = (per == pid) & (sgn * u > 0.2) & (sgn * u < 1.0 * D) & (v > 0.12 * D) & (v < 0.66 * D) & (n > -0.5 * D)
    eye = prot & (v < 0.18 * D)
    # faces of the old brow: black, in the box, whose plane position falls in dilate(oldm | stroke, 0.3 mm)
    cq = c - cb; ca_, cbb_ = cq @ ea, cq @ eb
    fi_, fj_ = np.round((HB - cbb_) * PPM - 0.5).astype(int), np.round((ca_ + HA) * PPM - 0.5).astype(int)
    inr = (fi_ >= 0) & (fi_ < H_) & (fj_ >= 0) & (fj_ < W_)
    zone2d = ndi.binary_dilation(oldm | stroke, iterations=int(0.3 * PPM))
    inz = np.zeros(len(F), bool); inz[inr] = zone2d[fi_[inr], fj_[inr]]
    newb = box & (sf < 0) & np.isin(L, [v8.SKIN, v8.BLACK]) & ~eye
    to_skin = box & inz & (L == v8.BLACK) & ~eye & ~(sf < 0) & np.isfinite(sf)
    before = float(ar[box & inz & (L == v8.BLACK) & ~eye].sum())
    L[to_skin] = v8.SKIN; L[newb] = v8.BLACK; prot[newb] = True; prot[to_skin] = False
    after = float(ar[newb].sum())
    wid = 2 * ra
    r_ = {"length_mm": round(float(L_tot), 2), "width_min_mm": round(float(wid[~tz].min()), 3),
          "width_mean_mm": round(float(wid[~tz].mean()), 3), "width_max_mm": round(float(wid.max()), 3),
          "taper_mm": TAPER, "rtip_mm": RTIP, "target_2d_mm2": round(float(Tm.sum()) / PPM ** 2, 3),
          "stroke_2d_mm2": round(float(stroke.sum()) / PPM ** 2, 3),
          "iou_stroke_vs_target_2d": round(float((stroke & Tm).sum()) / max(float((stroke | Tm).sum()), 1), 3),
          "old_2d_mm2": round(float(oldm.sum()) / PPM ** 2, 3), "old_brow_mm2": round(before, 3), "new_brow_mm2": round(after, 3),
          "to_skin_faces": int(to_skin.sum()), "cut_faces": int(ncut)}
    rep[side] = r_; print(who, side, r_)
    im = np.full(Tm.shape + (3,), 235, np.uint8)
    im[Tm] = (150, 150, 150); im[stroke] = (30, 30, 30)
    for mk_, col in ((oldm, (0, 0, 255)), (Tm, (0, 160, 0))):
        cn2, _ = cv2.findContours(mk_.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(im, cn2, -1, col, 1)
    cv2.imwrite(str(H0 / f"renders/b3{MODE[0]}_{who}_{side}.png"), im)
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
np.savez(OUT, **z)
json.dump(rep, open(H0 / f"work/b3{MODE[0]}.json", "w"), indent=1)
