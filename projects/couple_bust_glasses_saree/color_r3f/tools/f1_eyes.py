"""r3f: + CORNERS (bride: measured clay corners joined by a local hull).
r3e (owner on r3d, FRONT hero view: "Still don't fit whole eye correctly"): OPEN=sphere, run with the FRONT camera
frame (work/frames_front.json: right +x, up +z, normal -y = the hero camera).  The sculpted eyeball is a smooth convex
cap; the lids lie IN FRONT of it.  Robust quadratic surface fit to the depth map (start: 0.9 mm disk at the eye point,
trimmed), grow = the connected region within TOL mm of the fit (behind it allowed down to -BACK), refit on the grown
region, 5 rounds -> the whole visible eyeball corner to corner = the opening.  Writes the cyan outline sheet (_trace.png:
clay shading | current labels | design).
r3d (owner: "eye white not following clay it still has skin color in eye"): OPEN=ridge = the WHOLE sculpted
opening between the lid margins: flood from the eye centre over the front heightmap, blocked by the lid-margin valleys
(DoG 0.05/0.25 mm < -T); T grows until the flood would leak (touch the raster border or > AMAX mm2), the last tight
flood is kept, holes filled, convex hull, smoothed.  K env forces the iris factor.
r3c: the PROVEN semi-real eye (PROVEN_METHODS C3, RULES 4.10; teal bust + green-saree couple r1e e2_eyes.py),
designed per person in the eye_rules raster (face frame, glasses frame hidden), owner refused the r3 0.45 x W irises.
  opening = the sculpted almond (OPEN=clay: eye_rules' clay interior + its pointed corners PAD mm past the tips;
            OPEN=hull: convex hull of the current white + interior = the almond under the bride's sculpted lashes),
            SDF-smoothed (SIG), never grown -> white
  iris    = solid black circle, r = K x H (H = visible opening height at the opening's mid column, mean of both eyes:
            SAME radius and SAME gaze both eyes = centred in each almond, mirror-symmetric); K = 0.8, or 0.58 when
            H < 1.8 mm (narrow opening, with the 0.40 mm lash); top of the circle 0.15 r above the upper margin, so it
            touches the upper lid; clipped by both lids
  lash    = one constant band LASH mm above the upper margin over the opening's columns, square inner end, a small
            flick (FLX x FLY mm) at the OUTER corner; nothing black on the lower lid
  reset   = every black / white pixel of the window (opening dilated by WIN mm) outside the design -> skin (the bride's
            serrated sculpted lash spikes outside the band; white crumbs on the lower lid)
Faces take the majority of their pixels.  --exclude (glasses frame) faces are hidden in the raster and never change.
usage: c1_eyes.py IN.npz FRAMES.json WHO OUT.npz [--exclude mask.npy]"""
import sys, os, json, argparse
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
from skimage.morphology import convex_hull_image
from skimage.draw import polygon as skpoly
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
from face_trace import _ortho_raster, _crease_map  # noqa: E402

E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
SIG, WIN, PAD, FRONT, PPM, CT = E("SIG", 0.08), E("WIN", 1.0), E("PAD", 0.42), E("FRONT", 1.8), E("PPM", 80), E("CT", 1.0)
FLX, FLY, TOPC = E("FLX", 0.45), E("FLY", 0.22), E("TOPC", 0.15)
SK, BK, WH = 0, 1, 2
ap = argparse.ArgumentParser(); ap.add_argument("npz"); ap.add_argument("frames"); ap.add_argument("who"); ap.add_argument("out")
ap.add_argument("--exclude"); a_ = ap.parse_args()
fr = json.load(open(a_.frames))[a_.who]
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal")); D = float(fr["interocular_mm"])
z = dict(np.load(a_.npz)); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
C = V[F].mean(1)
keep0 = np.ones(len(F), bool)
if a_.exclude:
    keep0 &= ~np.load(a_.exclude).astype(bool)
L0 = L.copy(); A_ = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
OPEN = os.environ.get("OPEN", "clay")
eyes = {}
for k in ("l", "r"):
    e = np.asarray(fr[f"eye_{k}_3d"], float)
    sel = keep0 & (np.linalg.norm(C - e, axis=1) < 0.9 * D) & ((C - e) @ N < FRONT)
    fids = np.flatnonzero(sel)
    hu, hv = 0.55 * D, 0.32 * D
    hm, ids = _ortho_raster(V, F[fids], e, R, U, N, hu, hv, PPM)
    ok = ids >= 0; Hh, Ww = ids.shape
    lab = np.where(ok, L0[fids[np.maximum(ids, 0)]], -1)
    xs = (np.arange(Ww) + 0.5) / PPM - hu; ys = hv - (np.arange(Hh) + 0.5) / PPM
    low = (_crease_map(hm, PPM, 0.04) < CT) & ok
    lb, _ = ndi.label(low); ci, cj = Hh // 2, Ww // 2
    if lb[ci, cj] == 0:
        _, ind = ndi.distance_transform_edt(lb == 0, return_indices=True); ci, cj = ind[0][ci, cj], ind[1][ci, cj]
    inter = ndi.binary_fill_holes(lb == lb[ci, cj])
    A2, B2 = np.meshgrid(xs, ys)
    if OPEN == "sphere":
        _, ind0 = ndi.distance_transform_edt(~ok, return_indices=True)
        hmf = np.where(ok, hm, hm[ind0[0], ind0[1]]).astype(np.float64)
        TOL, BACK, R0 = E("TOL", 0.10), E("BACK", 0.35), E("R0", 0.9)
        rr2 = A2 ** 2 + B2 ** 2
        reg = ok & (rr2 < R0 ** 2)
        Xd = np.stack([np.ones_like(A2), A2, B2, A2 ** 2, A2 * B2, B2 ** 2], -1)
        for it in range(6):
            fit_m = reg.copy()
            for _ in range(3):
                cf, *_ = np.linalg.lstsq(Xd[fit_m], hmf[fit_m], rcond=None)
                res = hmf - Xd @ cf
                sdv = np.std(res[fit_m]); fit_m = reg & (np.abs(res) < max(2.5 * sdv, 0.02))
            cand = ok & (res < TOL) & (res > -BACK)
            lbs, _ = ndi.label(cand)
            ci2, cj2 = Hh // 2, Ww // 2
            if lbs[ci2, cj2] == 0:
                _, ind = ndi.distance_transform_edt(lbs == 0, return_indices=True); ci2, cj2 = ind[0][ci2, cj2], ind[1][ci2, cj2]
            new_reg = ndi.binary_fill_holes(lbs == lbs[ci2, cj2])
            new_reg = ndi.binary_opening(new_reg, iterations=max(1, int(0.06 * PPM)))
            lbo, _ = ndi.label(new_reg)
            if lbo[ci2, cj2] > 0:
                new_reg = lbo == lbo[ci2, cj2]
            if (new_reg ^ reg).sum() < 20:
                reg = new_reg; break
            reg = new_reg
        cornea = reg.copy()
        if os.environ.get("LIDS", "1") == "1":
            # lid lines = two minimum-cost paths (dynamic programming, |step| <= 2 px per column) along the crease
            # valleys (DoG 0.04/0.20 mm): the UPPER above the cornea centre, the LOWER below it; the cornea interior is
            # forbidden; the corners are the first columns, going out from the cornea, where the two paths meet
            dg = ndi.gaussian_filter(hmf, 0.04 * PPM) - ndi.gaussian_filter(hmf, 0.20 * PPM)
            ci0, cj0 = [int(round(t)) for t in np.argwhere(cornea).mean(0)]
            inner = ndi.binary_erosion(cornea, iterations=2)
            def dp(r0, r1):
                r0 = max(0, r0); r1 = min(Hh - 1, r1); n = r1 - r0 + 1
                c = dg[r0:r1 + 1].copy(); c[inner[r0:r1 + 1]] = 1.0; c[~ok[r0:r1 + 1]] = 0.2
                acc = np.zeros((n, Ww)); bp = np.zeros((n, Ww), np.int64); acc[:, 0] = c[:, 0]
                for j in range(1, Ww):
                    best = np.full(n, np.inf); arg = np.zeros(n, np.int64)
                    for d in (-2, -1, 0, 1, 2):
                        sh = np.full(n, np.inf)
                        if d >= 0: sh[d:] = acc[:n - d, j - 1] if d else acc[:, j - 1]
                        else: sh[:d] = acc[-d:, j - 1]
                        m = sh < best; best[m] = sh[m]; arg[m] = (np.arange(n) - d)[m]
                    acc[:, j] = best + c[:, j] + 0.002 * 0; bp[:, j] = arg
                path = np.zeros(Ww, np.int64); path[-1] = int(np.argmin(acc[:, -1]))
                for j in range(Ww - 1, 0, -1):
                    path[j - 1] = bp[path[j], j]
                return path + r0
            up_ = dp(ci0 - int(E("UPB", 1.6) * PPM), ci0 + int(0.25 * PPM))
            lo_p = dp(ci0 - int(0.25 * PPM), ci0 + int(E("LOB", 1.6) * PPM))
            gap = lo_p - up_
            jl = cj0
            while jl > 0 and gap[jl] > E("GAP", 0.08) * PPM: jl -= 1
            jr = cj0
            while jr < Ww - 1 and gap[jr] > E("GAP", 0.08) * PPM: jr += 1
            II_, JJ_ = np.mgrid[0:Hh, 0:Ww]
            lidO = (II_ > up_[None, :]) & (II_ < lo_p[None, :]) & (JJ_ >= jl) & (JJ_ <= jr) & ok
            inter = lidO | cornea
            print(f"  eye {k}: lid paths, corners {jl}..{jr} px, W {(jr - jl) / PPM:.2f} mm, opening {inter.sum() / PPM ** 2:.2f} mm2")
            ev_res = None
        # stage 2: the sclera = the flatter eyeball surface AROUND the cornea dome; fit it on a ring round the cornea
        # (cornea masked out), grow the region within (-BACK, TOL) of that fit, refit on the grown region, repeat
        dogb = ndi.gaussian_filter(hmf, 0.05 * PPM) - ndi.gaussian_filter(hmf, 0.25 * PPM)
        barrier = dogb < -E("TB", 0.03)          # lid-line valleys stop the growth (the outer corner runs on into the temple)
        if os.environ.get("LIDS", "1") != "1":
            d_out = ndi.distance_transform_edt(~cornea) / PPM
            barrier &= d_out > E("BFREE", 0.2)        # the cornea's own edge crease is not a lid line
            reg2 = ok & (d_out > 0.08) & (d_out < E("RING", 0.45))
            for it2 in range(8):
                fit_m = reg2 & ~cornea
                for _ in range(4):
                    cf, *_ = np.linalg.lstsq(Xd[fit_m], hmf[fit_m], rcond=None)
                    res = hmf - Xd @ cf
                    sdv = np.std(res[fit_m]); fit_m = fit_m & (np.abs(res) < max(2.0 * sdv, 0.015))
                cand = ok & ((((res < E("TOL2", 0.08)) & (res > -BACK)) & ~barrier) | cornea)
                lbs, _ = ndi.label(cand)
                ci2, cj2 = np.argwhere(cornea)[len(np.argwhere(cornea)) // 2]
                new_reg = ndi.binary_fill_holes(lbs == lbs[ci2, cj2])
                new_reg = ndi.binary_opening(new_reg, iterations=max(1, int(E("OPN", 0.10) * PPM)))
                lbo, _ = ndi.label(new_reg)
                if lbo[ci2, cj2] > 0:
                    new_reg = lbo == lbo[ci2, cj2]
                new_reg |= cornea
                if (new_reg ^ reg2).sum() < 30:
                    reg2 = new_reg; break
                reg2 = new_reg
            print(f"  eye {k}: sclera fit rounds {it2 + 1}, std {sdv:.3f}")
            # almond constraint: the cornea is clipped by both lids, so the opening stays inside the cornea's rows
            # (+-BANDM); going out from the cornea, each column's top / bottom may move at most STEP px from the
            # previous column (a leak is a jump), the run stops where the lids meet (height < GAP)
            rr_c = np.flatnonzero(cornea.any(1)); ctop, cbot = rr_c.min(), rr_c.max()
            bm = int(E("BANDM", 0.15) * PPM); STEP = int(E("STEP", 2))
            reg2 &= (np.arange(Hh)[:, None] >= ctop - bm) & (np.arange(Hh)[:, None] <= cbot + bm)
            cc_c = np.flatnonzero(cornea.any(0)); cj0 = int(cc_c.mean())
            out = np.zeros_like(reg2)
            for dirn in (-1, 1):
                rows = np.flatnonzero(reg2[:, cj0]); pt, pb = rows.min(), rows.max()
                j = cj0; hmax = 0; hmin = 1e9
                while 0 <= j < Ww:
                    rows = np.flatnonzero(reg2[:, j])
                    if len(rows) == 0: break
                    t_ = max(rows.min(), pt - STEP); b_ = min(rows.max(), pb + STEP)
                    inc = cornea[:, j].any()
                    if inc:
                        rc_ = np.flatnonzero(cornea[:, j]); t_ = min(t_, rc_.min()); b_ = max(b_, rc_.max())
                    elif b_ - t_ > pb - pt + 1:          # outside the cornea an almond only narrows
                        t_ = max(t_, pt); b_ = min(b_, pb)
                    h_ = b_ - t_
                    if h_ < E("GAP", 0.06) * PPM: break
                    hmax = max(hmax, h_)
                    if not inc:
                        if hmin < E("PINCH", 0.45) * hmax and h_ > hmin + 0.04 * PPM: break   # past the corner pinch
                        hmin = min(hmin, h_)
                    out[t_:b_ + 1, j] = True; pt, pb = t_, b_; j += dirn
            reg2 = out & ok
            inter = reg2
            ev_res = res
        print(f"  eye {k}: sphere fit rounds {it + 1}, opening {inter.sum() / PPM ** 2:.2f} mm2, "
              f"W {(np.ptp(np.flatnonzero(inter.any(0))) + 1) / PPM:.2f} mm, H {(np.ptp(np.flatnonzero(inter.any(1))) + 1) / PPM:.2f} mm")
        if os.environ.get("HULL", "1") == "1":
            inter = convex_hull_image(inter)
    elif OPEN == "ridge":
        hmf = np.where(ok, hm, np.nanmedian(hm[ok]))
        dog = ndi.gaussian_filter(hmf, 0.05 * PPM) - ndi.gaussian_filter(hmf, 0.25 * PPM)
        AMAX = E("AMAX", 14.0); prev = None; tused = None
        for T in np.arange(0.002, 0.08, 0.002):
            okp = (dog > -T) & ok
            lbp, _ = ndi.label(okp); si, sj = Hh // 2, Ww // 2
            if lbp[si, sj] == 0:
                _, ind = ndi.distance_transform_edt(lbp == 0, return_indices=True); si, sj = ind[0][si, sj], ind[1][si, sj]
            reg = lbp == lbp[si, sj]
            leak = reg[0].any() or reg[-1].any() or reg[:, 0].any() or reg[:, -1].any() or reg.sum() / PPM ** 2 > AMAX
            if leak:
                break
            prev = reg; tused = T
        inter = convex_hull_image(ndi.binary_fill_holes(prev))
        print(f"  eye {k}: ridge flood T {tused:.3f} mm, {prev.sum() / PPM ** 2:.2f} mm2 -> hull {inter.sum() / PPM ** 2:.2f} mm2")
    elif OPEN == "hull":
        wl, nw = ndi.label(lab == WH); keep = np.zeros_like(inter)
        for q in range(1, nw + 1):
            cm = wl == q
            if cm.sum() / PPM ** 2 > 0.005 and abs(A2[cm].mean()) < 0.3 * D and abs(B2[cm].mean()) < 0.12 * D:
                keep |= cm
        inter = convex_hull_image(keep | inter)
    else:
        cc = np.flatnonzero(inter.any(0)); pts = np.zeros_like(inter)
        for j0, dj in ((cc.min(), -1), (cc.max(), 1)):
            r0 = int(round(np.flatnonzero(inter[:, j0]).mean())); j1 = int(np.clip(j0 + dj * PAD * PPM, 0, Ww - 1))
            pts[r0, j1] = True
        inter = convex_hull_image(inter | pts)
    sd = ndi.distance_transform_edt(~inter) - ndi.distance_transform_edt(inter)
    sd = ndi.gaussian_filter(sd.astype(np.float64), SIG * PPM)
    O = ndi.binary_fill_holes(sd <= 0); lo_, n_ = ndi.label(O)
    if n_ > 1:
        O = lo_ == 1 + int(np.argmax(ndi.sum(np.ones_like(lo_), lo_, range(1, n_ + 1))))
    # r3f: CORNERS="l_out=x,y;r_in=x,y" = the clay eye corner (where the two lid lines meet) measured on the clay tile of
    # the _trace.png (raster px of that eye); the opening near that end (LOC mm) is joined to the corner by its convex
    # hull -> the white reaches the sculpted corner along the lid lines, then re-smoothed (SIG)
    for item in filter(None, os.environ.get("CORNERS", "").split(";")):
        nm, xy = item.split("="); kk_, end_ = nm.split("_")
        if kk_ != k:
            continue
        cxp, cyp = (int(t) for t in xy.split(","))
        occ = np.flatnonzero(O.any(0)); LOC = int(E("LOC", 1.0) * PPM)
        near = O.copy()
        if cxp < occ.mean():
            near[:, occ.min() + LOC:] = False
        else:
            near[:, :occ.max() - LOC] = False
        near[cyp, cxp] = True
        O = O | (convex_hull_image(near) & ok)
        sd = ndi.distance_transform_edt(~O) - ndi.distance_transform_edt(O)
        O = ndi.binary_fill_holes(ndi.gaussian_filter(sd.astype(np.float64), SIG * PPM) <= 0)
        print(f"  eye {k}: corner {end_} -> ({cxp},{cyp}), opening {O.sum() / PPM ** 2:.2f} mm2")
    if OPEN == "hull" and os.environ.get("LOWFIT", "1") == "1":
        # lower lid = the eyeball | lower-lid-ledge junction: per column the lowest white pixel (r3b removed the
        # ledge white except a step at the inner end), robust quadratic over the columns (the step's columns are
        # trimmed as outliers), the hull clipped below that smooth curve -> smooth lower lid, no step
        oc0 = np.flatnonzero(O.any(0)); jj, bb = [], []
        for j in oc0:
            w_ = np.flatnonzero((lab[:, j] == WH) & O[:, j])
            if len(w_):
                jj.append(j); bb.append(w_.max())
        jj = np.array(jj, float); bb = np.array(bb, float)
        span = oc0.max() - oc0.min(); mid = (jj > oc0.min() + 0.1 * span) & (jj < oc0.max() - 0.1 * span)
        m = mid.copy()
        for _ in range(4):
            cf = np.polyfit(jj[m], bb[m], 2); res = bb - np.polyval(cf, jj)
            m = mid & (res < 0.05 * PPM)
        fitb = np.polyval(cf, np.arange(Ww))
        O &= (np.arange(Hh)[:, None] <= fitb[None, :])
        sd = ndi.distance_transform_edt(~O) - ndi.distance_transform_edt(O)
        O = ndi.binary_fill_holes(ndi.gaussian_filter(sd.astype(np.float64), SIG * PPM) <= 0)
        lo_, n_ = ndi.label(O)
        if n_ > 1:
            O = lo_ == 1 + int(np.argmax(ndi.sum(np.ones_like(lo_), lo_, range(1, n_ + 1))))
    oc = np.flatnonzero(O.any(0)); top = np.full(Ww, -1); bot = np.full(Ww, -1)
    for j in oc:
        r_ = np.flatnonzero(O[:, j]); top[j], bot[j] = r_.min(), r_.max()
    cx = int(round(0.5 * (oc.min() + oc.max())))
    H = (bot[cx] - top[cx] + 1) / PPM
    eyes[k] = dict(hm=hm, e=e, fids=fids, ids=ids, ok=ok, lab=lab, O=O, oc=oc, top=top, bot=bot, cx=cx, H=H, shape=(Hh, Ww),
                   W=(oc.max() - oc.min() + 1) / PPM)
Hm = float(np.mean([v["H"] for v in eyes.values()]))
K = E("K", 0.8 if Hm >= 1.8 else 0.58)
LASH = E("LASH", 0.45)
r_mm = K * Hm; rpx = r_mm * PPM
info = {"H_mean_mm": round(Hm, 3), "K": K, "iris_r_mm": round(r_mm, 3), "lash_mm": LASH}
pics = []; trace_pics = []
for k, ev in eyes.items():
    Hh, Ww = ev["shape"]; O, oc, top, bot, cx = ev["O"], ev["oc"], ev["top"], ev["bot"], ev["cx"]
    lab, ids, ok, fids = ev["lab"], ev["ids"], ev["ok"], ev["fids"]
    II, JJ = np.mgrid[0:Hh, 0:Ww]
    cy = top[cx] - TOPC * rpx + rpx
    iris = ((II - cy) ** 2 + (JJ - cx) ** 2 <= rpx ** 2) & O
    sdo = ndi.distance_transform_edt(~O) / PPM - ndi.distance_transform_edt(O) / PPM
    above = np.zeros_like(O)
    for j in oc:
        above[:top[j] + 2, j] = True
    lash = above & (sdo <= LASH) & (sdo >= -0.03)
    lash[:, :oc.min()] = False; lash[:, oc.max() + 1:] = False
    T0 = int(E("T0", 0.0) * (oc.max() - oc.min()))        # r3f: no lash on the inner T0 share (proven bride e2_eyes LASH_T0)
    if T0 > 0:
        if k == "l":
            lash[:, oc.max() - T0:] = False
        else:
            lash[:, :oc.min() + T0] = False
    # outer corner flick: 'l' eye's outer corner is the low-column end (o - D/2 R), 'r' the high end
    jo = oc.min() if k == "l" else oc.max(); s = -1 if k == "l" else 1
    p0 = (top[jo], jo); p1 = (top[jo] - LASH * PPM, jo - s * 0.15 * PPM)
    tip = (top[jo] - FLY * PPM - 0.5 * LASH * PPM, jo + s * FLX * PPM)
    rr, cc_ = skpoly([p0[0], p1[0], tip[0]], [p0[1], p1[1], tip[1]], shape=(Hh, Ww))
    flick = np.zeros_like(O); flick[rr, cc_] = True
    lash |= flick
    design = np.full((Hh, Ww), -1)
    design[O] = WH; design[iris] = BK; design[lash] = BK
    window = ndi.binary_dilation(O | lash, iterations=int(WIN * PPM)) & ok
    fi = fids[ids[window]]; dv = design[window]; dv = np.where(dv < 0, SK, dv)
    oldv = lab[window]
    dv = np.where((dv == SK) & ~np.isin(oldv, [BK, WH]), oldv, dv)
    uf, inv = np.unique(fi, return_inverse=True)
    cnt = np.zeros((len(uf), 8)); np.add.at(cnt, (inv.ravel(), np.clip(dv, 0, 7).ravel()), 1)
    newl = np.argmax(cnt, 1)
    L[uf] = newl
    # faces the front raster does not see (cornea-edge and lid-margin grooves): centroid projected into the raster,
    # kept when within DTOL of the visible surface there -> the design label (old black/white outside it -> skin)
    DTOL = E("DTOL", 0.25)
    seen = np.zeros(len(F), bool); seen[uf] = True
    hid = fids[~seen[fids]]
    if len(hid):
        qq = C[hid] - ev["e"]
        pj = ((qq @ R + hu) * PPM).astype(int); pi = ((hv - qq @ U) * PPM).astype(int)
        inb = (pj >= 0) & (pj < Ww) & (pi >= 0) & (pi < Hh)
        hid, pj, pi, qq = hid[inb], pj[inb], pi[inb], qq[inb]
        wv = window[pi, pj] & ok[pi, pj] & ((qq @ N) > ev["hm"][pi, pj] - DTOL)
        hid, pj, pi = hid[wv], pj[wv], pi[wv]
        dl = design[pi, pj]
        newh = np.where(dl >= 0, dl, np.where(np.isin(L0[hid], [BK, WH]), SK, L0[hid]))
        L[hid] = newh
        uf = np.concatenate([uf, hid])
    if E("BAND3D", 0) > 0:
        # r3f: the band in 3D.  The front projection paints every sculpted lash fin that stands IN FRONT of the band
        # black (seen from +-60 they are black fans with skin tips).  Lash faces (black, projected outside the opening)
        # farther than LASH + BAND3D mm (3D) from the upper lid margin (opening top row + 1 on the eyeball surface) and
        # farther than BAND3D from the flick's surface -> skin.
        from scipy.spatial import cKDTree
        hmE = ev["hm"]; mp = []
        for j in oc:
            i_ = min(top[j] + 1, Hh - 1)
            if ok[i_, j]:
                mp.append(ev["e"] + ((j + 0.5) / PPM - hu) * R + (hv - (i_ + 0.5) / PPM) * U + hmE[i_, j] * N)
        fl = np.argwhere(flick & ok)
        fp = ev["e"][None] + ((fl[:, 1:2] + 0.5) / PPM - hu) * R[None] + (hv - (fl[:, 0:1] + 0.5) / PPM) * U[None] + hmE[fl[:, 0], fl[:, 1]][:, None] * N[None]
        lf = uf[L[uf] == BK]
        qq = C[lf] - ev["e"]
        pj = np.clip(((qq @ R + hu) * PPM).astype(int), 0, Ww - 1); pi = np.clip(((hv - qq @ U) * PPM).astype(int), 0, Hh - 1)
        lf = lf[~O[pi, pj]]
        if E("BANDVIS", 0) > 0:          # faces SEEN in the front raster keep the front design (the band stays >= LASH wide
            lf = lf[~seen[lf]]           # from the front); only fin faces hidden from the front turn skin
        dm, _ = cKDTree(np.asarray(mp)).query(C[lf])
        df = cKDTree(fp).query(C[lf])[0] if len(fp) else np.full(len(lf), np.inf)
        far = lf[(dm > LASH + E("BAND3D", 0)) & (df > E("BAND3D", 0))]
        L[far] = SK
        info.setdefault("band3d", {})[k] = {"fins_black_to_skin_mm2": round(float(A_[far].sum()), 3), "faces": int(len(far))}
        print(f"  eye {k}: band3d: {len(far)} fin faces black -> skin, {A_[far].sum():.3f} mm2")
    if E("IMIN", 0) > 0:
        # r3f: black crumbs (fin bases cut by the 3D band) = black face components (shared edges) < IMIN mm2 -> skin
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        bf = np.unique(uf[L[uf] == BK]); Fb = F[bf]
        ee = np.concatenate([Fb[:, [0, 1]], Fb[:, [1, 2]], Fb[:, [2, 0]]]); ee.sort(1)
        fi_ = np.tile(np.arange(len(bf)), 3); key = ee[:, 0] * (len(V) + 1) + ee[:, 1]
        oo = np.argsort(key); ks = key[oo]; sm_ = ks[1:] == ks[:-1]
        g_ = coo_matrix((np.ones(sm_.sum()), (fi_[oo][:-1][sm_], fi_[oo][1:][sm_])), shape=(len(bf), len(bf)))
        nc_, lb_ = connected_components(g_, directed=False)
        ar_ = np.bincount(lb_, weights=A_[bf], minlength=nc_)
        crumbs = bf[ar_[lb_] < E("IMIN", 0)]
        L[crumbs] = SK
        info.setdefault("crumbs", {})[k] = {"black_to_skin_mm2": round(float(A_[crumbs].sum()), 3), "components": int((ar_ < E("IMIN", 0)).sum())}
        print(f"  eye {k}: {int((ar_ < E('IMIN', 0)).sum())} black crumbs -> skin, {A_[crumbs].sum():.3f} mm2")
    ch = uf[L[uf] != L0[uf]]
    spikes = ch[(L0[ch] == BK) & (L[ch] == SK)]
    vis_iris = iris.sum() / PPM ** 2
    lw = np.flatnonzero(O.any(0))
    info[k] = {"W_mm": round(ev["W"], 3), "H_mm": round(ev["H"], 3), "opening_mm2": round(O.sum() / PPM ** 2, 3),
               "iris_visible_mm2": round(float(vis_iris), 3),
               "white_left_mm": round((cx - rpx - oc.min()) / PPM, 3), "white_right_mm": round((oc.max() - cx - rpx) / PPM, 3),
               "black_to_skin_mm2": round(float(A_[spikes].sum()), 3),
               "white_to_skin_mm2": round(float(A_[ch[(L0[ch] == WH) & (L[ch] == SK)]].sum()), 3),
               "skin_to_eye_mm2": round(float(A_[ch[(L0[ch] == SK)]].sum()), 3), "faces_changed": int(len(ch))}
    vis = np.full((Hh, Ww, 3), 200, np.uint8); vis[lab == SK] = (230, 186, 168); vis[lab == BK] = (25, 25, 25); vis[lab == WH] = (250, 250, 250)
    vd = vis.copy(); vd[window & (design < 0) & np.isin(lab, [BK, WH])] = (230, 186, 168)
    vd[design == WH] = (250, 250, 250); vd[design == BK] = (25, 25, 25)
    hmf2 = np.where(ok, ev["hm"], np.nanmedian(ev["hm"][ok]))
    gy_, gx_ = np.gradient(ndi.gaussian_filter(hmf2, 0.02 * PPM)); nz = 1.0 / np.sqrt(1 + (gx_ * PPM) ** 2 + (gy_ * PPM) ** 2)
    shade = np.clip(255 * (0.25 + 0.75 * nz * (0.6 + 0.4 * np.clip(-gy_ * PPM * nz + gx_ * PPM * nz * 0.3 + 0.5, 0, 1))), 0, 255).astype(np.uint8)
    clay = np.stack([shade] * 3, -1); clay[~ok] = 90
    edge = O & ~ndi.binary_erosion(O, iterations=max(1, int(0.02 * PPM)))
    edge = ndi.binary_dilation(edge, iterations=1)
    tiles = []
    for t in (clay.copy(), vis.copy(), vd.copy()):
        t[edge] = (0, 220, 255); tiles.append(t)
    trace_pics.append(np.concatenate(tiles, 1))
    pics.append(np.concatenate([vis, vd], 1))
z["l"] = L.astype(z["l"].dtype)
np.savez(a_.out, **z)
Image.fromarray(np.concatenate(pics, 0)).save(a_.out.replace(".npz", "_design.png"))
Image.fromarray(np.concatenate(trace_pics, 0)).save(a_.out.replace(".npz", "_trace.png"))
json.dump(info, open(a_.out + ".json", "w"), indent=1); print(a_.who, json.dumps(info))
