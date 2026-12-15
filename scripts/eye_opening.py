"""eye_opening.py: trace the SCULPTED eye opening (the almond between the lid margins, corner to corner) on the clay,
and check a paint against it.  Shared, any job, semi-real and Pixar.

WHY (owner 2026-12-15, couple bust: the groom's eyes failed 3 rounds, "why you didn't catch that error earlier"):
every eye step AND the checker (qa/eye_rules.py) traced only the CORNEA dome (~3 mm wide) as the opening, so the white
filled the middle of the almond and the checker measured against the same wrong outline.  This is the trace that fixed
it (couple bust r3e, tools/e1_eyes.py OPEN=sphere), as ONE shared function used by the eye step and by the checkers.

TRACE (front camera of the face: right / up / normal, glasses hidden; everything in eye-relative units, so a 5 mm and
a 14 mm eye distance run the same code: scale s = interocular / 13.93, raster 100 / s px per mm):
  1 cornea   robust quadratic surface fit to the depth map in a 0.9 mm disk at the eye point, region = connected
             pixels within (-0.35, +0.10) mm of the fit, refit, 6 rounds  (= what the old code called the opening)
  2 sclera   a second quadratic fitted on a 0.08-0.45 mm ring round the cornea (cornea masked out), region grown
             within (-0.35, +0.08) mm of it, refit on the grown region, 8 rounds
  3 almond   the lids clip the cornea, so the opening stays inside the cornea's rows (+-0.15 mm); going out from the
             cornea each column's top / bottom may move <= 2 px per column (a leak into the temple or the lower lid is
             a jump), outside the cornea the run only narrows, it stops at the corner pinch (lids meet)
  4 smooth   signed distance blurred 0.08 mm, largest piece
  5 choose   the fits are fragile on some sculpts (lid overhangs, a ridge across the cornea, small heads), so the
             trace runs as 10 variants (CANDIDATES) and the outline best supported by LID MARGINS wins (lid_support:
             the surface just outside the outline is in front of the surface just inside); of the equally supported
             ones the median area.  Support < 0.85 = UNSURE.
LIMITS (measured 2026-12-15): Pixar eyes with a sculpted iris disc / catchlight (white tee): the trace follows the
iris rings (report only, --style pixar).  A cornea dome wider than ~65 % of the opening leaves too little sclera for
stage 2 (the trace stays cornea-sized, support ~0.8 = UNSURE).  Lens or frame in front of the eye: pass --exclude.
About 1.5 min per person (GPU raster + 10 fits per eye).
FAILED, do not repeat (couple bust r3e REPORT.md): single surface fit (cornea only, 2.7 mm), sclera growth without
the almond constraint (temple leak 8.7 mm), lid-groove valley barrier (stops at the cornea's own edge crease),
minimum-cost lid paths (hug the cornea), crease-ring interior (eye_rules before 2026-12-15: cornea only).

CHECK (check_paint): in the same raster,
  skin_inside_mm2    non-eye colour (not white / black) inside the almond eroded by --margin (0.10 mm = the trace
                     tolerance).  FAIL > 0.15 mm2 per eye: 0.16 mm2 is one 0.4 x 0.4 mm nozzle dot, the smallest
                     patch the U1 prints as its own colour; r3c / r3d had 3-6 mm2 (white on the cornea only).
  white_outside_mm2  white on the LIDS: outside the almond by more than the lid-margin shelf (0.6 mm x s; the teal
                     bust, printed and approved, has white on that shelf: white_on_lid_margin_mm2 1.3-1.7, info only),
                     within 1 mm beyond.  Same limit, but a WARN, not a FAIL
                     (--fail-white gates it): the printed teal bust still has 0.29-0.32 mm2 past the shelf at the corners.
  iris disc          (2026-12-16, owner on the couple bust bride: "Here iris still not good") iris_discs() looks for a
                     SCULPTED iris disc in both eyes (circle fit to the curvature edges inside the almond, same
                     polarity and radius in both eyes).  When both eyes have one: FAIL if the painted iris edges are
                     on average more than 0.25 x s mm from the disc edges (rows inside the almond), and white on the
                     lids becomes a FAIL (a sculpt with iris discs has sculpted lid rims too).  This holds for a DISH
                     disc (inside lower: an iris).  A DOME disc may be the cornea bulge: WARN only (--fail-dome gates
                     it).  --no-disc skips the check.
  lid support        fraction of the outline with a lid step behind it; < 0.85 = UNSURE (reported, never a FAIL).
  A FAIL must hold for every equally supported candidate trace (10 variants: BACK 0.35 / 0.6 x sclera rounds 8 / 25
  x cornea neck cut strict / loose, + 2 with the first sclera fit on the ring's side lobes).
LIMIT  Pixar eyes with a SCULPTED iris disc / catchlight (white tee): the fits follow the iris rings, not the lids.
       --style pixar reports the numbers as INFO (no FAIL).
  white_W_over_W     painted white+iris width / almond width (info; < 0.8 = the white does not reach the corners).

usage: python scripts/eye_opening.py IN.npz FRAMES.json WHO [--exclude glasses.npy] [--out DIR] [--check]
           [--labels skin,black,white=0,1,2] [--eye-labels 1,2] [--margin 0.10] [--max-skin 0.15] [--max-white 0.15]
       FRAMES.json[WHO] = origin, right, up, normal, interocular_mm, optional eye_l_3d / eye_r_3d (fig.py measure).
       npz keys v, f, l (or verts, faces, labels).  --out writes WHO_eye_open.json (outline polygons in front-camera
       mm and 3-D, corners, W, H), WHO_eye_open_{l,r}_faces.npy (face mask) and WHO_eye_open.png (clay + cyan outline |
       paint + outline).  Exit 1 with --check when an eye FAILs.
python:  import eye_opening as EO
         t = EO.trace_eye(V, F, eye_point, right, up, normal, interocular, keep=~glasses)      # one eye
         c = EO.check_paint(t, L, skin=0, eye_labels=(1, 2), white=2)
         t["O"] mask, t["outline_mm"], t["outline_3d"], t["W"], t["H"], t["corners_mm"], t["faces"] (ids of the faces
         inside), t["cornea"] (stage 1, for the record), t["ppm"], t["xs"], t["ys"], t["ids"], t["fids"], t["hm"]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

REF_D = 13.93          # interocular (mm) of the model the constants were tuned on (couple bust groom, 130 mm bust)
REF_PPM = 100.0        # px per eye-relative mm
# eye-relative mm (x s = real mm)
P0 = dict(R0=0.9, TOL=0.10, BACK=0.35, OPEN1=0.06, RING=0.45, RING0=0.08, TOL2=0.08, OPEN2=0.10, BANDM=0.15, STEP=2,
          GAP=0.06, PINCH=0.45, SIG=0.08, FRONT=1.8, HU=0.55, HV=0.32, ROUNDS2=8, NECK=1, SIDE=0)


def _pick(lbl, ci, cj):
    """the label at (ci, cj), or the nearest labelled pixel's."""
    if lbl[ci, cj] == 0:
        _, ind = ndi.distance_transform_edt(lbl == 0, return_indices=True)
        ci, cj = ind[0][ci, cj], ind[1][ci, cj]
    return lbl[ci, cj]


def _cut_necks(reg, ci, cj, pinch, grow):
    """keep the part of a region reached from column cj without passing a neck: walking out column by column along
    the vertical run that overlaps the previous one, stop once the run has been below `pinch` x the tallest run and
    then grows again by > `grow` px (the fit leaked through a lid corner into the cheek or the nose side: saree couple)."""
    Hh, Ww = reg.shape
    col = np.flatnonzero(reg[:, cj])
    if len(col) == 0:
        return reg
    lb, _ = ndi.label(reg[:, cj]); k0 = lb[ci] if lb[ci] else lb[col[np.argmin(np.abs(col - ci))]]
    r0 = np.flatnonzero(lb == k0); out = np.zeros_like(reg)
    for dirn in (-1, 1):
        t_, b_ = r0.min(), r0.max(); j = cj; hmax = b_ - t_; hmin = 1e9
        while 0 <= j < Ww:
            lbj, n = ndi.label(reg[:, j])
            ids_ = np.unique(lbj[t_:b_ + 1]); ids_ = ids_[ids_ > 0]
            if len(ids_) == 0:
                break
            rows = np.flatnonzero(np.isin(lbj, ids_)); t_, b_ = rows.min(), rows.max(); h = b_ - t_
            if hmin < pinch * hmax and h > hmin + grow:
                break
            hmax = max(hmax, h); hmin = min(hmin, h)
            out[rows, j] = True; j += dirn
    return out


def trace_heightmap(hm, ok, seed=None, params=None, log=None):
    """hm: height along the face normal in EYE-RELATIVE mm (real mm / s), REF_PPM px per unit, rows down; ok: valid px.
    seed (row, col) = the eye point (default: the raster centre).  -> dict(O, cornea, sclera, rounds)."""
    p = dict(P0); p.update(params or {})
    PPM = REF_PPM
    Hh, Ww = hm.shape
    ci0, cj0 = seed if seed is not None else (Hh // 2, Ww // 2)
    _, ind0 = ndi.distance_transform_edt(~ok, return_indices=True)
    hmf = np.where(ok, hm, hm[ind0[0], ind0[1]]).astype(np.float64)
    xs = (np.arange(Ww) - cj0) / PPM; ys = (ci0 - np.arange(Hh)) / PPM
    A2, B2 = np.meshgrid(xs, ys)
    Xd = np.stack([np.ones_like(A2), A2, B2, A2 ** 2, A2 * B2, B2 ** 2], -1)
    SUB = np.zeros((Hh, Ww), bool); SUB[::3, ::3] = True          # least squares on every 9th pixel (speed)
    # 1 cornea
    reg = ok & (A2 ** 2 + B2 ** 2 < p["R0"] ** 2)
    if reg.sum() < 50:
        return None
    for it in range(6):
        fit_m = reg.copy()
        for _ in range(3):
            if fit_m.sum() < 20:
                fit_m = reg
            fs = fit_m & SUB if (fit_m & SUB).sum() >= 200 else fit_m
            cf, *_ = np.linalg.lstsq(Xd[fs], hmf[fs], rcond=None)
            res = hmf - Xd @ cf
            sdv = np.std(res[fit_m]); fit_m = reg & (np.abs(res) < max(2.5 * sdv, 0.02))
        cand = ok & (res < p["TOL"]) & (res > -p["BACK"])
        lbs, _ = ndi.label(cand)
        new = ndi.binary_fill_holes(lbs == _pick(lbs, ci0, cj0))
        new = ndi.binary_opening(new, iterations=max(1, int(p["OPEN1"] * PPM)))
        lbo, _ = ndi.label(new)
        if not new.any():
            break
        new = lbo == _pick(lbo, ci0, cj0)
        done = (new ^ reg).sum() < 20
        reg = new
        if done:
            break
    # NECK strict: a dome's column heights only fall going out (cuts the saree bride's leak under the lid overhang);
    # loose: only a real pinch cuts (the couple bust bride's cornea has a sculpted vertical ridge that strict cuts at)
    cornea = (_cut_necks(reg, ci0, cj0, 0.9, int(0.12 * PPM)) if p["NECK"] else _cut_necks(reg, ci0, cj0, p["PINCH"], int(0.04 * PPM)))
    if cornea.sum() < 50:
        return None
    # 2 sclera
    d_out = ndi.distance_transform_edt(~cornea) / PPM
    reg2 = ok & (d_out > p["RING0"]) & (d_out < p["RING"])
    if p["SIDE"]:
        # first sclera fit on the ring's side lobes only (the middle 60 % of the cornea's rows): above and below the
        # cornea the ring lies on the lids, and a fit that locks onto a lid finds no sclera (synthetic eye)
        rr0 = np.flatnonzero(cornea.any(1)); mid0 = 0.5 * (rr0.min() + rr0.max()); hh0 = 0.3 * (rr0.max() - rr0.min())
        side = reg2 & (np.abs(np.arange(Hh)[:, None] - mid0) <= hh0)
        if side.sum() >= 200:
            reg2 = side
    cpx = np.argwhere(cornea); ci2, cj2 = cpx[len(cpx) // 2]
    it2 = 0
    if reg2.sum() >= 50:
        for it2 in range(int(p["ROUNDS2"])):
            fit_m = reg2 & ~cornea
            if fit_m.sum() < 50:
                break
            for _ in range(4):
                fs = fit_m & SUB if (fit_m & SUB).sum() >= 200 else fit_m
                cf, *_ = np.linalg.lstsq(Xd[fs], hmf[fs], rcond=None)
                res = hmf - Xd @ cf
                sdv = np.std(res[fit_m]); nf = fit_m & (np.abs(res) < max(2.0 * sdv, 0.015))
                if nf.sum() < 50:
                    break
                fit_m = nf
            cand = ok & (((res < p["TOL2"]) & (res > -p["BACK"])) | cornea)
            lbs, _ = ndi.label(cand)
            new = ndi.binary_fill_holes(lbs == lbs[ci2, cj2])
            new = ndi.binary_opening(new, iterations=max(1, int(p["OPEN2"] * PPM)))
            lbo, _ = ndi.label(new)
            if lbo[ci2, cj2] > 0:
                new = lbo == lbo[ci2, cj2]
            new |= cornea
            done = (new ^ reg2).sum() < 30
            reg2 = new
            if done:
                break
    else:
        reg2 = cornea.copy()
    reg2 = reg2 | cornea
    sclera = reg2.copy()
    # 3 almond
    rr_c = np.flatnonzero(cornea.any(1)); ctop, cbot = rr_c.min(), rr_c.max()
    bm = int(p["BANDM"] * PPM); STEP = int(p["STEP"])
    rowi = np.arange(Hh)[:, None]
    reg2 = reg2 & (rowi >= ctop - bm) & (rowi <= cbot + bm)
    cc_c = np.flatnonzero(cornea.any(0)); cjm = int(cc_c.mean())
    out = np.zeros_like(reg2)
    for dirn in (-1, 1):
        rows = np.flatnonzero(reg2[:, cjm]); pt, pb = rows.min(), rows.max()
        j = cjm; hmax = 0; hmin = 1e9
        while 0 <= j < Ww:
            rows = np.flatnonzero(reg2[:, j])
            if len(rows) == 0:
                break
            t_ = max(rows.min(), pt - STEP); b_ = min(rows.max(), pb + STEP)
            inc = cornea[:, j].any()
            if inc:
                rc_ = np.flatnonzero(cornea[:, j]); t_ = min(t_, rc_.min()); b_ = max(b_, rc_.max())
            elif b_ - t_ > pb - pt + 1:                 # outside the cornea an almond only narrows
                t_ = max(t_, pt); b_ = min(b_, pb)
            h_ = b_ - t_
            if h_ < p["GAP"] * PPM:
                break
            hmax = max(hmax, h_)
            if not inc:
                if hmin < p["PINCH"] * hmax and h_ > hmin + 0.04 * PPM:
                    break                               # past the corner pinch
                hmin = min(hmin, h_)
            out[t_:b_ + 1, j] = True; pt, pb = t_, b_; j += dirn
    inter = out & ok
    if inter.sum() < 50:
        return None
    # 4 smooth
    sd = ndi.distance_transform_edt(~inter) - ndi.distance_transform_edt(inter)
    sd = ndi.gaussian_filter(sd.astype(np.float64), p["SIG"] * PPM)
    O = ndi.binary_fill_holes(sd <= 0); lo_, n_ = ndi.label(O)
    if n_ > 1:
        O = lo_ == 1 + int(np.argmax(ndi.sum(np.ones_like(lo_), lo_, range(1, n_ + 1))))
    if log and False:
        log(f"    cornea {cornea.sum() / PPM ** 2:.2f} -> sclera {sclera.sum() / PPM ** 2:.2f} -> almond {O.sum() / PPM ** 2:.2f} "
            f"(eye-relative mm2; cornea rounds {it + 1}, sclera rounds {it2 + 1})")
    return dict(O=O, cornea=cornea, sclera=sclera)


def lid_support(hm, ok, O, step=0.06):
    """fraction of the outline that sits at a lid margin: the surface 0.05-0.30 (eye-relative mm) OUTSIDE the outline
    is more than `step` in front of the surface 0.08 inside it (a lid lies in front of the eyeball).  A trace that
    stops in the middle of the sclera, or leaks over a lid, has outline without that step.  hm in eye-relative mm."""
    _, ind = ndi.distance_transform_edt(~ok, return_indices=True)
    h = ndi.gaussian_filter(np.where(ok, hm, hm[ind[0], ind[1]]).astype(np.float64), 2)
    sd = ndi.gaussian_filter(ndi.distance_transform_edt(~O) - ndi.distance_transform_edt(O), 3)
    gy, gx = np.gradient(sd); g = np.hypot(gx, gy) + 1e-9; gx /= g; gy /= g
    b = np.argwhere(O & ~ndi.binary_erosion(O))
    if len(b) == 0:
        return 0.0, b, np.zeros(0, bool)
    H, W = O.shape

    def samp(d):
        i = np.clip(np.round(b[:, 0] + gy[b[:, 0], b[:, 1]] * d).astype(int), 0, H - 1)
        j = np.clip(np.round(b[:, 1] + gx[b[:, 0], b[:, 1]] * d).astype(int), 0, W - 1)
        return h[i, j]
    st = np.max([samp(d) for d in (5, 10, 15, 20, 25, 30)], 0) - samp(-8)
    good = st > step
    return float(good.mean()), b, good


# the trace is run with these variants (BACK, sclera rounds, cornea neck cut, side-lobe first fit); the one whose outline is best supported by lid margins wins
CANDIDATES = tuple(dict(BACK=b, ROUNDS2=r, NECK=n) for n in (1, 0) for b in (0.35, 0.6) for r in (8, 25)) + (
    dict(BACK=0.35, ROUNDS2=8, SIDE=1), dict(BACK=0.35, ROUNDS2=25, SIDE=1))
MIN_SUPPORT = 0.85      # below this the trace is UNSURE (the checker reports, it does not FAIL)


def _raster(V, F, e, R, U, N, hu, hv, ppm):
    """height map + face ids, GPU (face_trace._ortho_raster); numpy z-buffer when there is no GL context."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from face_trace import _ortho_raster
        return _ortho_raster(V, F, e, R, U, N, hu, hv, ppm)
    except Exception:
        return _raster_np(V, F, e, R, U, N, hu, hv, ppm)


def _raster_np(V, F, e, R, U, N, hu, hv, ppm):
    W = max(int(round(2 * hu * ppm)), 16); H = max(int(round(2 * hv * ppm)), 16)
    Q = V - e
    x = (Q @ R + hu) * ppm - 0.5; y = (hv - Q @ U) * ppm - 0.5; zz = Q @ N
    hm = np.full((H, W), -np.inf); ids = np.full((H, W), -1, np.int32)
    for fi, (a, b, c) in enumerate(F):
        xa, xb, xc, ya, yb, yc = x[a], x[b], x[c], y[a], y[b], y[c]
        x0, x1 = int(np.floor(min(xa, xb, xc))), int(np.ceil(max(xa, xb, xc)))
        y0, y1 = int(np.floor(min(ya, yb, yc))), int(np.ceil(max(ya, yb, yc)))
        if x1 < 0 or y1 < 0 or x0 >= W or y0 >= H:
            continue
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
        den = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
        if abs(den) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        w0 = ((yb - yc) * (gx - xc) + (xc - xb) * (gy - yc)) / den
        w1 = ((yc - ya) * (gx - xc) + (xa - xc) * (gy - yc)) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
        zf = w0 * zz[a] + w1 * zz[b] + w2 * zz[c]
        sub = hm[y0:y1 + 1, x0:x1 + 1]; si = ids[y0:y1 + 1, x0:x1 + 1]
        m &= zf > sub
        sub[m] = zf[m]; si[m] = fi
    return np.where(ids >= 0, hm, np.nan).astype(np.float32), ids


def trace_eye(V, F, eye, right, up, normal, interocular, keep=None, params=None, front=None, cent=None, log=None):
    """Trace one eye.  V, F: mesh (mm); eye: 3-D point on / near the eyeball; right, up, normal: the face's front
    camera (normal points OUT of the face, toward the viewer); keep: bool per face (False = hidden: glasses).
    -> dict or None when no eyeball surface is found."""
    p = dict(P0); p.update(params or {})
    e, R, U, N = (np.asarray(x, np.float64) for x in (eye, right, up, normal))
    R = R / np.linalg.norm(R); N = N - (N @ R) * R; N /= np.linalg.norm(N); U = np.cross(N, R) * np.sign(np.cross(N, R) @ U)
    D = float(interocular); s = D / REF_D; ppm = REF_PPM / s
    C = V[F].mean(1) if cent is None else cent
    FR = p["FRONT"] * s if front is None else front
    sel = (np.linalg.norm(C - e, axis=1) < 0.9 * D) & ((C - e) @ N < FR)
    if keep is not None:
        sel &= keep
    fids = np.flatnonzero(sel)
    if len(fids) < 20:
        return None
    hu, hv = p["HU"] * D, p["HV"] * D
    hm, ids = _raster(V, F[fids], e, R, U, N, hu, hv, ppm)
    ok = ids >= 0
    Hh, Ww = ids.shape
    hr = np.where(ok, hm, 0.0) / s
    cands = []
    for cp in ((params,) if (params and params.get("SINGLE")) else CANDIDATES):
        q = dict(p); q.update(cp or {})
        tc = trace_heightmap(hr, ok, params=q)
        if tc is None:
            continue
        sp, bpx, good = lid_support(hr, ok, tc["O"])
        tc.update(support=sp, bpx=bpx, good=good, cand=dict(cp or {}))
        cands.append(tc)
    if not cands:
        return None
    best = max(c["support"] for c in cands)
    top = sorted([c for c in cands if c["support"] >= best - 0.05], key=lambda c: c["O"].sum())
    t = top[(len(top) - 1) // 2]                      # of the equally supported traces: the median area
    if log:
        log("    candidates (BACK, rounds: W-area mm2 @ support): " + ", ".join(
            f"{c['cand'].get('BACK', p['BACK'])}/{int(c['cand'].get('ROUNDS2', p['ROUNDS2']))}{'' if c['cand'].get('NECK', 1) else 'n'}{'s' if c['cand'].get('SIDE') else ''}: {c['O'].sum() / REF_PPM ** 2 * s * s:.2f} @ {c['support']:.2f}"
            for c in cands) + f" -> {t['cand']}")
    O = t["O"]; alts = [c["O"] for c in top if c is not t]
    xs = (np.arange(Ww) + 0.5) / ppm - hu; ys = hv - (np.arange(Hh) + 0.5) / ppm
    oc = np.flatnonzero(O.any(0)); orow = np.flatnonzero(O.any(1))
    cx = int(round(0.5 * (oc.min() + oc.max())))
    top = np.full(Ww, -1); bot = np.full(Ww, -1)
    for j in oc:
        r_ = np.flatnonzero(O[:, j]); top[j], bot[j] = r_.min(), r_.max()
    Wmm = (oc.max() - oc.min() + 1) / ppm; Hmm = (bot[cx] - top[cx] + 1) / ppm
    # outline polygon (front camera mm, origin = the eye point) and 3-D
    from skimage import measure
    cs = measure.find_contours(np.pad(O, 1).astype(float), 0.5)
    cpx = max(cs, key=len) - 1.0
    ox = (cpx[:, 1] + 0.5) / ppm - hu; oy = hv - (cpx[:, 0] + 0.5) / ppm
    _, indk = ndi.distance_transform_edt(~ok, return_indices=True)
    hmf = np.where(ok, hm, hm[indk[0], indk[1]])
    ri = np.clip(np.round(cpx[:, 0]).astype(int), 0, Hh - 1); rj = np.clip(np.round(cpx[:, 1]).astype(int), 0, Ww - 1)
    o3 = e + ox[:, None] * R + oy[:, None] * U + hmf[ri, rj][:, None] * N
    corners = []
    for j in (oc.min(), oc.max()):
        r0 = int(round(np.flatnonzero(O[:, j]).mean()))
        corners.append(dict(mm=[float(xs[j]), float(ys[r0])],
                            p3=[float(v) for v in (e + xs[j] * R + ys[r0] * U + hmf[r0, j] * N)]))
    # faces inside: majority of the seen pixels; unseen faces by their centroid (within 0.25 s of the visible surface)
    inside = np.bincount(ids[ok & O], minlength=len(fids)); total = np.bincount(ids[ok], minlength=len(fids))
    fin = (total > 0) & (inside * 2 > total)
    hid = np.flatnonzero(total == 0)
    if len(hid):
        qq = C[fids[hid]] - e
        pj = ((qq @ R + hu) * ppm).astype(int); pi = ((hv - qq @ U) * ppm).astype(int)
        inb = (pj >= 0) & (pj < Ww) & (pi >= 0) & (pi < Hh)
        pj, pi = np.clip(pj, 0, Ww - 1), np.clip(pi, 0, Hh - 1)
        fin[hid] = inb & O[pi, pj] & ok[pi, pj] & ((qq @ N) > hmf[pi, pj] - 0.25 * s)
    return dict(support=t["support"], sure=bool(t["support"] >= MIN_SUPPORT), alts=alts,
                bpx=t["bpx"], good=t["good"], O=O, cornea=t["cornea"], sclera=t["sclera"], hm=hm, ids=ids, ok=ok, fids=fids, faces=fids[fin], ppm=ppm, s=s,
                xs=xs, ys=ys, top=top, bot=bot, cx=cx, W=float(Wmm), H=float(Hmm), H_max=float((len(orow)) / ppm),
                area=float(O.sum() / ppm ** 2), cornea_W=float((np.ptp(np.flatnonzero(t["cornea"].any(0))) + 1) / ppm),
                outline_mm=np.stack([ox, oy], 1), outline_3d=o3, corners=corners,
                frame=dict(eye=e.tolist(), right=R.tolist(), up=U.tolist(), normal=N.tolist(), hu=hu, hv=hv))


def check_paint(t, L, skin=0, white=2, eye_labels=(1, 2), margin=0.10, max_skin=0.15, max_white=0.15, reach=1.0, shelf=0.6,
                fail_white=False):
    """Paint against the traced almond (trace_eye result t; L = labels of the whole mesh).  -> dict with verdict."""
    ppm = t["ppm"]; ok = t["ok"]
    lab = np.where(ok, np.asarray(L)[t["fids"][np.maximum(t["ids"], 0)]], -1)
    mpx = max(1, int(round(margin * ppm))); spx = max(mpx, int(round(shelf * t.get("s", 1.0) * ppm)))
    iseye = np.isin(lab, list(eye_labels))

    def one(O):
        core = ndi.binary_erosion(O, iterations=mpx)
        bad_in = core & ok & ~iseye
        grown = ndi.binary_dilation(O, iterations=mpx)
        win = ndi.binary_dilation(O, iterations=int(round(reach * ppm)) + spx)
        wout = win & ~ndi.binary_dilation(O, iterations=spx) & ok & (lab == white)
        return bad_in, wout, core, grown, win, win & ~grown & ok & (lab == white)
    O = t["O"]
    bad_in, wout, core, grown, win, wrim = one(O)
    if "bpx" in t and len(t["bpx"]) and not t["good"].all():
        # where the outline has no lid step behind it (debug image: yellow) the trace was cut short across the
        # eyeball, so white beyond it is not "on the lid": not counted (bride r3k outer corner, 0.4 mm2)
        un = np.zeros_like(O); bb = t["bpx"][~t["good"]]; un[bb[:, 0], bb[:, 1]] = True
        dist_un = ndi.distance_transform_edt(~un); gd = np.zeros_like(O); bg = t["bpx"][t["good"]]; gd[bg[:, 0], bg[:, 1]] = True
        wout = wout & ~(dist_un < ndi.distance_transform_edt(~gd))
    skin_in = float((bad_in & (lab == skin)).sum() / ppm ** 2); other_in = float((bad_in & (lab != skin)).sum() / ppm ** 2)
    raw_in = float((O & ok & ~iseye).sum() / ppm ** 2)
    white_out = float(wout.sum() / ppm ** 2)
    # a FAIL must hold for every equally supported trace of this eye (t["alts"]): the minimum decides
    in_min, out_min = skin_in + other_in, white_out
    for Oa in t.get("alts", []):
        b2, w2 = one(Oa)[:2]
        in_min = min(in_min, float(b2.sum() / ppm ** 2)); out_min = min(out_min, float(w2.sum() / ppm ** 2))
    wi = (lab == white) & O
    # the painted eye = white + black components that touch the almond's core
    pe, _ = ndi.label(iseye & win)
    idp = np.unique(pe[core & iseye]); idp = idp[idp > 0]
    pm = np.isin(pe, idp) & grown
    pc = np.flatnonzero(pm.any(0))
    wW = float((pc.max() - pc.min() + 1) / ppm) if len(pc) else 0.0
    r = dict(W_mm=round(t["W"], 3), H_mm=round(t["H"], 3), almond_mm2=round(t["area"], 3), cornea_W_mm=round(t["cornea_W"], 3),
             lid_support=round(t.get("support", 1.0), 3),
             skin_inside_mm2=round(in_min, 3), skin_inside_this_trace_mm2=round(skin_in + other_in, 3),
             skin_inside_raw_mm2=round(raw_in, 3), other_colour_inside_mm2=round(other_in, 3),
             white_outside_mm2=round(out_min, 3), white_outside_this_trace_mm2=round(white_out, 3),
             white_on_lid_margin_mm2=round(float(wrim.sum() / ppm ** 2), 3),
             white_in_almond_mm2=round(float(wi.sum() / ppm ** 2), 3), painted_W_mm=round(wW, 3),
             painted_W_over_W=round(wW / max(t["W"], 1e-9), 3))
    fails = []
    if r["skin_inside_mm2"] > max_skin:
        fails.append(f"skin inside the sculpted eye {r['skin_inside_mm2']} mm2 > {max_skin}")
    warns = []
    if r["white_outside_mm2"] > max_white:
        (fails if fail_white else warns).append(f"white on the lids {r['white_outside_mm2']} mm2 > {max_white}")
    r["warns"] = warns
    r["fails"] = fails
    r["verdict"] = ("FAIL" if fails else "PASS") if t.get("sure", True) else "UNSURE"
    if not t.get("sure", True):
        r["note"] = f"trace not supported by lid margins ({r['lid_support']} < {MIN_SUPPORT}): look at the debug image"
    r["_bad_in"] = bad_in; r["_white_out"] = wout; r["_lab"] = lab
    return r


# ---------------------------------------------------------------- sculpted iris disc (2026-12-16, couple bust r3k)
DISC = dict(R_MIN=0.80, R_MAX=1.60, SIG=0.03, IN=0.15, MIN_ARC=0.30, MIN_SUPPORT=0.55, K=3.0, STEP=0.10, LAM=0.5, MAX_OFF=0.25, MAX_DR=0.30)


def _circle_fit(x, y):
    """least-squares circle through points -> cx, cy, r."""
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]; b = x * x + y * y
    c = np.linalg.lstsq(A, b, rcond=None)[0]
    return float(c[0]), float(c[1]), float(np.sqrt(max(c[2] + c[0] ** 2 + c[1] ** 2, 0.0)))


def iris_disc(t, params=None, polarity=None, radius=None):
    """Find a SCULPTED iris disc on the eyeball of a trace (trace_eye result): a raised / grooved circular edge.
    The edge map is the absolute curvature (Laplacian of the height map, smoothed SIG mm) inside the almond; circles
    of radius R_MIN..R_MAX (x s) are scored by the share of their arc inside the almond that lies on an edge
    (curvature > K x the median inside the almond), then refined by a least-squares fit to the edge pixels near the
    winner.  The edge has a POLARITY: +1 = DISH (the surface just inside the circle is lower than just outside, after
    removing the eyeball's own shape with a quadric fit: the iris is a shallow dish, couple bust bride), -1 = DOME
    (inside higher).  Circles are scored per polarity, and both eyes of a face use the same one (iris_discs): scored
    on |curvature| alone, or on groove / ridge lines, a circle on the WRONG SIDE of the one strong edge line won on
    the bride's left eye (tried 2026-12-16).  polarity None = the better of the two.
    -> dict(found, cx, cy (front-camera mm, origin = the eye point), r, support, arc, polarity, p3 (3-D centre),
    both={+1: ..., -1: ...}); found = support >= MIN_SUPPORT and arc >= MIN_ARC.  A smooth eyeball gives found False."""
    q = dict(DISC); q.update(params or {})
    ppm = t["ppm"]; s = t.get("s", 1.0); ok = t["ok"]; O = t["O"]
    hm = np.where(ok, t["hm"], np.nanmedian(t["hm"][ok])).astype(np.float64)
    lapS = ndi.laplace(ndi.gaussian_filter(hm, q["SIG"] * s * ppm)) * ppm * ppm * s; lap = np.abs(lapS)
    ins = ndi.binary_erosion(O, iterations=max(1, int(round(q["IN"] * s * ppm)))) & ok
    if ins.sum() < 50:
        return dict(found=False, support=0.0, arc=0.0)
    med = float(np.median(lap[ins])); thr = q["K"] * max(med, 1e-9)
    E = ndi.binary_dilation((lap > thr) & ins, iterations=1)
    i_, j_ = np.nonzero(ins); x_ = j_ / ppm; y_ = i_ / ppm
    Aq = np.c_[np.ones(len(x_)), x_, y_, x_ * x_, x_ * y_, y_ * y_]; cq = np.linalg.lstsq(Aq, hm[i_, j_], rcond=None)[0]
    gi_, gj_ = np.mgrid[0:O.shape[0], 0:O.shape[1]]; xg = gj_ / ppm; yg = gi_ / ppm
    res = ndi.gaussian_filter(hm, q["SIG"] * s * ppm) - (cq[0] + cq[1] * xg + cq[2] * yg + cq[3] * xg * xg + cq[4] * xg * yg + cq[5] * yg * yg)
    H, W = O.shape; oc = np.flatnonzero(O.any(0)); orow = np.flatnonzero(O.any(1))
    th = np.linspace(0, 2 * np.pi, 144, endpoint=False); ct, st = np.cos(th), np.sin(th)
    rr = np.arange(q["R_MIN"], q["R_MAX"] + 1e-9, 0.025) * s * ppm
    dl = max(3.0, q["STEP"] * s * ppm)
    hu, hv = t["frame"]["hu"], t["frame"]["hv"]
    e0, R, U, N = (np.asarray(t["frame"][k_], float) for k_ in ("eye", "right", "up", "normal"))

    def samp(a, cj, ci, r):
        pj = np.clip(np.round(cj[:, None] + r * ct[None]).astype(int), 0, W - 1)
        pi = np.clip(np.round(ci[:, None] + r * st[None]).astype(int), 0, H - 1)
        return a[pi, pj]

    def score(cj, ci, r):
        pj = np.round(cj[:, None] + r * ct[None]).astype(int); pi = np.round(ci[:, None] + r * st[None]).astype(int)
        inb = (pj >= 0) & (pj < W) & (pi >= 0) & (pi < H)
        pj = np.clip(pj, 0, W - 1); pi = np.clip(pi, 0, H - 1)
        a = inb & ins[pi, pj]; e = a & E[pi, pj]
        pol = samp(res, cj, ci, r + dl) - samp(res, cj, ci, r - dl)
        arc = a.mean(1); n = np.maximum(a.sum(1), 1); w = (arc >= q["MIN_ARC"]) * r / (rr[-1] * len(th))
        ep = (e & (pol > 0)).sum(1); em = (e & (pol < 0)).sum(1); sp = ep / n; sm = em / n
        # score = edge LENGTH explained minus LAM x the arc inside the almond with no edge (a share-only score let a
        # small circle lying wholly inside the almond beat the real, lid-clipped disc: bride left eye, r 0.72 for 1.05)
        return (ep - q["LAM"] * (a.sum(1) - ep)) * w, (em - q["LAM"] * (a.sum(1) - em)) * w, sp, sm, arc
    j0, j1, i0, i1 = oc.min(), oc.max(), orow.min() - int(0.5 * s * ppm), orow.max() + int(0.5 * s * ppm)
    best = {1: (-9.0, 0, 0, 0, 0.0, 0.0), -1: (-9.0, 0, 0, 0, 0.0, 0.0)}
    gj, gi = np.meshgrid(np.arange(j0, j1 + 1, 4), np.arange(i0, i1 + 1, 4)); gj = gj.ravel().astype(float); gi = gi.ravel().astype(float)
    byr = {1: [], -1: []}
    for r in rr:
        a_, b_, sp, sm, arc = score(gj, gi, r)
        for pz, sc, su in ((1, a_, sp), (-1, b_, sm)):
            k = int(np.argmax(sc))
            byr[pz].append((float(sc[k]), gj[k], gi[k], float(r), float(su[k]), float(arc[k])))
            if sc[k] > best[pz][0]:
                best[pz] = (float(sc[k]), gj[k], gi[k], float(r), float(su[k]), float(arc[k]))
    out = {}
    if radius is not None:                             # shared radius of both eyes (iris_discs): the best circle of that size
        for pz in (1, -1):
            best[pz] = min(byr[pz], key=lambda e_: abs(e_[3] - radius * ppm))
    for pz in (1, -1):
        _, bj, bi, br, _, _ = best[pz]
        gj2, gi2 = np.meshgrid(np.arange(bj - 5, bj + 6), np.arange(bi - 5, bi + 6)); gj2 = gj2.ravel(); gi2 = gi2.ravel()
        for r in br + (np.arange(-3, 4) if radius is None else np.zeros(1)):
            a_, b_, sp, sm, arc = score(gj2, gi2, r)
            sc, su = (a_, sp) if pz == 1 else (b_, sm)
            k = int(np.argmax(sc))
            if sc[k] > best[pz][0]:
                best[pz] = (float(sc[k]), gj2[k], gi2[k], float(r), float(su[k]), float(arc[k]))
        sc, cj, ci, r, sup, arc = best[pz]
        ei, ej = np.nonzero(E); rad = np.hypot(ej - cj, ei - ci); m = np.abs(rad - r) < 0.06 * s * ppm
        if m.any():                                    # refine on the edge pixels of this polarity near the winner
            ux = (ej[m] - cj) / np.maximum(rad[m], 1e-9); uy = (ei[m] - ci) / np.maximum(rad[m], 1e-9)
            def at(d_):
                return res[np.clip(np.round(ei[m] + d_ * uy).astype(int), 0, H - 1), np.clip(np.round(ej[m] + d_ * ux).astype(int), 0, W - 1)]
            mm = np.flatnonzero(m)[(at(dl) - at(-dl)) * pz > 0]
            if len(mm) >= 30:
                fj, fi, fr = _circle_fit(ej[mm].astype(float), ei[mm].astype(float))
                if radius is None and abs(fr - r) < 0.15 * s * ppm and np.hypot(fj - cj, fi - ci) < 0.15 * s * ppm:
                    cj, ci, r = fj, fi, fr
        cx = (cj + 0.5) / ppm - hu; cy = hv - (ci + 0.5) / ppm
        ii = int(np.clip(round(ci), 0, H - 1)); jj = int(np.clip(round(cj), 0, W - 1))
        out[pz] = dict(found=bool(sup >= q["MIN_SUPPORT"] and arc >= q["MIN_ARC"]), cx=float(cx), cy=float(cy), r=float(r / ppm),
                       score=round(float(sc), 3), support=round(float(sup), 3), arc=round(float(arc), 3), polarity=pz,
                       p3=[float(v) for v in (e0 + cx * R + cy * U + hm[ii, jj] * N)], cpx=(float(cj), float(ci)), rpx=float(r))
    pz = polarity if polarity in (1, -1) else (1 if out[1]["score"] >= out[-1]["score"] else -1)
    d = dict(out[pz]); d["both"] = out; d["_E"] = E
    d["by_r"] = {z: [(e_[3] / ppm, e_[0]) for e_ in byr[z]] for z in (1, -1)}
    return d


def iris_discs(tl, tr, params=None):
    """Both eyes of one face: the same edge polarity AND the same radius in both (the pair with the larger summed
    score; a sculpt has two equal irises, and one eye often shows only one side of its disc: the bride's left eye
    alone fitted r 0.69 on its one strong edge line, the pair gives ~1.0).  -> (dl, dr)."""
    a = iris_disc(tl, params) if tl is not None else None; b = iris_disc(tr, params) if tr is not None else None
    if a is None or b is None or "by_r" not in a or "by_r" not in b:
        return a, b
    bestz = None
    for z in (1, -1):
        for (ra, sa), (rb, sb) in zip(a["by_r"][z], b["by_r"][z]):
            if bestz is None or sa + sb > bestz[0]:
                bestz = (sa + sb, z, 0.5 * (ra + rb))
    _, z, r = bestz
    return iris_disc(tl, params, polarity=z, radius=r), iris_disc(tr, params, polarity=z, radius=r)


def painted_iris(t, L, black=1, white=2):
    """The painted iris of a trace: the black blob inside the almond that touches white (lashes excluded by taking the
    blob that owns the longest black/white border), circle fitted to that border. -> dict(cx, cy, r) or None."""
    ppm = t["ppm"]; ok = t["ok"]; O = t["O"]
    lab = np.where(ok, np.asarray(L)[t["fids"][np.maximum(t["ids"], 0)]], -1)
    Og = ndi.binary_dilation(O, iterations=max(1, int(round(0.15 * t.get("s", 1.0) * ppm))))
    bk = (lab == black) & Og; wh = (lab == white)
    # only the border INSIDE the almond (0.15 x s mm from its edge): along the lids the black is the lash, and a solid
    # lash touching the white all along the upper lid pulled the fit to r 1.6-2.6 mm (couple bust r3k, first run)
    core = ndi.binary_erosion(O, iterations=max(1, int(round(0.15 * t.get("s", 1.0) * ppm))))
    border = bk & core & ndi.binary_dilation(wh, iterations=1)
    bi, bj = np.nonzero(border)
    if len(bi) < 20:
        return None
    x, y = bj.astype(float), bi.astype(float); s_ = t.get("s", 1.0)
    # RANSAC circle (r 0.5-1.8 x s mm), then a least-squares fit on its inliers: a plain robust fit followed the
    # lash / white border when the trace leaked (bride r3k right eye: r 2.3 mm for a 1.0 mm iris)
    rng = np.random.default_rng(0); best = None; n = len(x)
    for _ in range(400):
        i3 = rng.choice(n, 3, replace=False)
        try:
            cj, ci, r = _circle_fit(x[i3], y[i3])
        except Exception:
            continue
        if not (0.5 * s_ * ppm <= r <= 1.8 * s_ * ppm):
            continue
        k_ = np.abs(np.hypot(x - cj, y - ci) - r) < 2.0
        if best is None or k_.sum() > best.sum():
            best = k_
    if best is None or best.sum() < 20:
        return None
    cj, ci, r = _circle_fit(x[best], y[best])
    hu, hv = t["frame"]["hu"], t["frame"]["hv"]
    return dict(cx=float((cj + 0.5) / ppm - hu), cy=float(hv - (ci + 0.5) / ppm), r=float(r / ppm), cpx=(cj, ci), rpx=r)


def check_iris(t, L, black=1, white=2, params=None, disc=None):
    """Paint against the sculpted iris disc.  FAIL when a disc is found and the painted iris EDGES are on average
    more than MAX_OFF x s mm from the disc edges (0.25: about half a nozzle line; the bride of the couple bust was
    0.5-0.7 mm off and the owner circled both eyes), or there is no painted iris.  Centre and radius are reported."""
    q = dict(DISC); q.update(params or {}); s = t.get("s", 1.0); q_off = q["MAX_OFF"]
    d = iris_disc(t, params) if disc is None else disc
    r = dict(disc_found=d["found"], disc_support=d.get("support"), disc_arc=d.get("arc"), disc_polarity=d.get("polarity"), fails=[])
    if not d["found"]:
        r["verdict"] = "NO_DISC"; return r
    r.update(disc_cx=round(d["cx"], 3), disc_cy=round(d["cy"], 3), disc_r=round(d["r"], 3))
    p = painted_iris(t, L, black, white)
    if p is None:
        r["fails"].append("sculpted iris disc but no painted iris found"); r["verdict"] = "FAIL"; return r
    off = float(np.hypot(p["cx"] - d["cx"], p["cy"] - d["cy"])); dr = p["r"] - d["r"]
    r.update(paint_cx=round(p["cx"], 3), paint_cy=round(p["cy"], 3), paint_r=round(p["r"], 3), centre_off_mm=round(off, 3), dr_mm=round(dr, 3))
    # what decides: the iris EDGES, row by row inside the almond (0.15 x s mm from its outline).  The lids clip the
    # disc, so only its left and right arcs show; a circle centre fitted to two side arcs is loose up / down (the same
    # bride eye gave cy 0.70 and 0.53 on two meshes), the edges are not.  Per row: |paint left edge - disc left edge|
    # and the same on the right; a row with no black at the disc counts its whole chord.
    ppm = t["ppm"]; ok = t["ok"]; O = t["O"]
    lab = np.where(ok, np.asarray(L)[t["fids"][np.maximum(t["ids"], 0)]], -1)
    core = ndi.binary_erosion(O, iterations=max(1, int(round(0.15 * s * ppm)))); cj, ci = d["cpx"]; rp = d["rpx"]
    dl_, dr_ = [], []
    for i in np.flatnonzero(core.any(1)):
        h2 = rp * rp - (i - ci) ** 2
        if h2 <= 0:
            continue
        a_, b_ = cj - np.sqrt(h2), cj + np.sqrt(h2); cols = np.flatnonzero(core[i]); c0, c1 = cols.min(), cols.max()
        bk = np.flatnonzero((lab[i] == black) & O[i])
        if len(bk) == 0:
            dl_.append(b_ - a_); dr_.append(b_ - a_); continue
        runs = np.split(bk, np.flatnonzero(np.diff(bk) > 1) + 1)
        ov = [max(0.0, min(q[-1], b_) - max(q[0], a_)) for q in runs]; q = runs[int(np.argmax(ov))]
        if max(ov) <= 0:
            dl_.append(b_ - a_); dr_.append(b_ - a_); continue
        if c0 + 2 <= a_ <= c1 - 2: dl_.append(abs(q[0] - a_))            # an edge counts only where the row shows it
        if c0 + 2 <= b_ <= c1 - 2: dr_.append(abs(q[-1] - b_))
    el = float(np.mean(dl_) / ppm) if dl_ else 0.0; er = float(np.mean(dr_) / ppm) if dr_ else 0.0
    eo = max(el, er); r.update(edge_off_left_mm=round(el, 3), edge_off_right_mm=round(er, 3), edge_off_mm=round(eo, 3))
    if eo > q_off * s:
        r["fails"].append(f"painted iris edge {eo:.2f} mm from the sculpted disc edge > {q_off * s:.2f}")
    r["verdict"] = "FAIL" if r["fails"] else "PASS"
    return r


def debug_image(t, L=None, palette=None, check=None):
    """clay (shaded height map) + cyan outline [| paint + outline, faults red (skin inside) / magenta (white outside)]."""
    ppm = t["ppm"]; ok = t["ok"]; O = t["O"]
    hmf = np.where(ok, t["hm"], np.nanmedian(t["hm"][ok]))
    gy_, gx_ = np.gradient(ndi.gaussian_filter(hmf, 0.02 * ppm)); nz = 1.0 / np.sqrt(1 + (gx_ * ppm) ** 2 + (gy_ * ppm) ** 2)
    shade = np.clip(255 * (0.25 + 0.75 * nz * (0.6 + 0.4 * np.clip(-gy_ * ppm * nz + gx_ * ppm * nz * 0.3 + 0.5, 0, 1))), 0, 255).astype(np.uint8)
    clay = np.stack([shade] * 3, -1); clay[~ok] = 90
    edge = ndi.binary_dilation(O & ~ndi.binary_erosion(O, iterations=2), iterations=1)
    cedge = t["cornea"] & ~ndi.binary_erosion(t["cornea"], iterations=2)
    a = clay.copy(); a[cedge] = (255, 170, 0); a[edge] = (0, 220, 255)
    if "bpx" in t and len(t["bpx"]):
        un = np.zeros_like(O); bb = t["bpx"][~t["good"]]; un[bb[:, 0], bb[:, 1]] = True
        a[ndi.binary_dilation(un, iterations=3)] = (255, 255, 0)      # outline with no lid step behind it
    tiles = [a]
    if L is not None:
        lab = np.where(ok, np.asarray(L)[t["fids"][np.maximum(t["ids"], 0)]], -1)
        pal = np.array(palette if palette is not None else [(230, 186, 168), (25, 25, 25), (250, 250, 250)] + [(150, 110, 90)] * 30, np.uint8)
        b = np.full(lab.shape + (3,), 200, np.uint8); b[ok] = pal[np.clip(lab[ok], 0, len(pal) - 1)]
        if check is not None:
            b[check["_bad_in"]] = (255, 40, 40); b[check["_white_out"]] = (255, 0, 255)
        b[edge] = (0, 220, 255); tiles.append(b)
    return np.concatenate(tiles, 1)


def load_mesh(path):
    z = np.load(path)
    kv = "v" if "v" in z.files else "verts"; kf = "f" if "f" in z.files else "faces"
    kl = "l" if "l" in z.files else ("labels" if "labels" in z.files else None)
    return z[kv].astype(np.float64), z[kf].astype(np.int64), (z[kl].astype(np.int64) if kl else None), z


def eye_points(fr):
    o, R = np.asarray(fr["origin"], float), np.asarray(fr["right"], float); D = float(fr["interocular_mm"])
    return {k: (np.asarray(fr[f"eye_{k}_3d"], float) if f"eye_{k}_3d" in fr else o + (-1 if k == "l" else 1) * 0.5 * D * R)
            for k in ("l", "r")}


def trace_person(V, F, fr, keep=None, params=None, log=None, cent=None):
    """both eyes of one frames.json entry -> {'l': trace or None, 'r': ...}."""
    cent = V[F].mean(1) if cent is None else cent
    out = {}
    for k, e in eye_points(fr).items():
        if log:
            log(f"  eye {k}:")
        out[k] = trace_eye(V, F, e, fr["right"], fr["up"], fr["normal"], fr["interocular_mm"], keep=keep, params=params,
                           cent=cent, log=log)
    return out


def auto_frames(mesh_path, palette=None, log=print):
    """frames for every face of a mesh WITHOUT a frames.json: MediaPipe on the texture (frgb / rgb) or on the paint
    (the same face search as qa/face_gate.py).  -> {"face0": frame, ...}; frame as fig.py measure writes it
    (eye_l = the viewer-left eye) + view_yaw."""
    root = Path(__file__).resolve().parent
    for q in (root, root.parent, root / "qa", root / "auto"):
        if str(q) not in sys.path:
            sys.path.insert(0, str(q))
    import clay_parts as CP
    import face_features as FF
    from qa_az import render as RD
    P = CP.load_part(str(mesh_path)); z = np.load(mesh_path)
    L = P.L.astype(np.int64)
    rgb = None
    for k in ("frgb", "rgb"):
        if k in z.files and len(z[k]) == len(L):
            rgb = z[k].astype(np.float64); break
    if rgb is None:
        hexes = palette or ["#E6BAA8", "#0E0E10", "#FFFFFF"] + ["#8D4931"] * 40
        pal = np.array([[int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for h in hexes], float)
        rgb = pal[np.clip(L, 0, len(pal) - 1)]
    det, mp = FF._detector()
    E = RD.EmbreeIds(P.V, P.F)
    out = {}
    for i, f in enumerate(FF.find_faces(RD, E, P, rgb, det, mp, log=log)):
        got = FF.face_view(RD, E, P, rgb, det, mp, f, 50.0)
        if got is None:
            continue
        img, ids, fr, Lm, yaw = got
        if not FF.face_sane(img, ids, Lm)[0]:
            continue
        lm3 = FF._landmarks_3d(P, ids, Lm)
        fd = frame_from_landmarks(lm3, fr["d"], fr["s"], fr["u"])
        if fd is not None:
            fd["view_yaw"] = float(yaw); out[f"face{len(out)}"] = fd
    return out


def frame_from_landmarks(lm3, view_d, right, up):
    """MediaPipe landmarks lifted to 3-D (face_features._landmarks_3d) + the face view axes -> a frames.json entry.
    Eye point = the iris-centre landmark on the mesh (468 / 473), else the mean of the lid ring."""
    EYE = dict(R=[33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246],
               L=[362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398])
    IR = dict(R=468, L=473)
    pts = {}
    for side in ("R", "L"):
        ring = [lm3[i] for i in EYE[side] if i < len(lm3) and lm3[i] is not None]
        if len(ring) < 8:
            return None
        c = np.mean(ring, 0)
        ic = lm3[IR[side]] if len(lm3) > IR[side] and lm3[IR[side]] is not None else None
        if ic is not None and np.linalg.norm(np.asarray(ic) - c) < 0.35 * np.ptp(np.asarray(ring), 0).max():
            c = np.asarray(ic, float)
        pts[side] = c
    R, U, N = np.asarray(right, float), np.asarray(up, float), -np.asarray(view_d, float)
    a, b = pts["R"], pts["L"]
    if (a - b) @ R > 0:
        a, b = b, a                                  # a = viewer-left
    return dict(origin=((a + b) / 2).tolist(), right=R.tolist(), up=U.tolist(), normal=N.tolist(),
                interocular_mm=float(np.linalg.norm(b - a)), eye_l_3d=a.tolist(), eye_r_3d=b.tolist())


def public(t):
    """json-able summary of one trace."""
    return dict(W_mm=round(t["W"], 3), H_mm=round(t["H"], 3), H_max_mm=round(t["H_max"], 3), area_mm2=round(t["area"], 3),
                cornea_W_mm=round(t["cornea_W"], 3), lid_support=round(t["support"], 3), sure=t["sure"], corners=t["corners"], frame=t["frame"], faces=int(len(t["faces"])),
                outline_mm=np.round(t["outline_mm"][::3], 3).tolist(), outline_3d=np.round(t["outline_3d"][::3], 3).tolist())


def _one_person(a, who, fr, V, F, L, keep, cent, prm, SK, WH, EL, BK=1):
    tr = trace_person(V, F, fr, keep=keep, params=prm, log=print, cent=cent)
    res = {}; pics = []; nf = 0; nu = 0
    print(f"eye_opening {a.npz} {who}")
    discs = {}
    if not a.no_disc and tr.get("l") is not None and tr.get("r") is not None:
        discs = dict(zip(("l", "r"), iris_discs(tr["l"], tr["r"])))
        if not (discs["l"]["found"] and discs["r"]["found"]):        # a sculpt has two discs or none
            for d_ in discs.values():
                d_["found"] = False
    for k, t in tr.items():
        if t is None:
            res[k] = dict(error="no eyeball surface at the eye point"); nf += 1; print(f"  {k}: no eyeball surface found: FAIL"); continue
        res[k] = public(t); c = None
        line = (f"  {k}: almond {t['W']:.2f} x {t['H']:.2f} mm ({t['area']:.2f} mm2; cornea alone {t['cornea_W']:.2f} wide; "
                f"lid support {t['support']:.2f})")
        if a.check and L is not None:
            dk = discs.get(k); has = bool(dk and dk["found"])
            c = check_paint(t, L, SK, WH, EL, a.margin, a.max_skin, a.max_white, fail_white=a.fail_white or (has and dk.get("polarity") == 1))
            if dk is not None:
                ci = check_iris(t, L, BK, WH, disc=dk); c["iris"] = ci
                # a DISH is an iris; a DOME may be the cornea bulge of a semi-real eye (couple bust groom: r 1.3 dome,
                # paint 0.6-0.7 mm lower: not judged yet), so a dome only WARNs unless --fail-dome
                if ci["verdict"] == "FAIL" and a.disc_info:
                    c["warns"] = c["warns"] + ["INFO (--disc-info, eyes approved as painted): " + x for x in ci["fails"]]
                elif ci["verdict"] == "FAIL" and (ci.get("disc_polarity") == 1 or a.fail_dome):
                    if c["verdict"] != "UNSURE":
                        c["fails"] = c["fails"] + ci["fails"]; c["verdict"] = "FAIL"
                elif ci["verdict"] == "FAIL":
                    c["warns"] = c["warns"] + ["dome disc: " + x for x in ci["fails"]]
            res[k]["check"] = {q: v for q, v in c.items() if not q.startswith("_")}
            if a.style.startswith("pixar") and c["verdict"] == "FAIL":
                c["verdict"] = "INFO"
            res[k]["check"]["verdict"] = c["verdict"]
            nf += c["verdict"] == "FAIL"; nu += c["verdict"] in ("UNSURE", "INFO")
            line += (f" | skin inside {c['skin_inside_mm2']} mm2, white on lids {c['white_outside_mm2']} mm2, "
                     f"painted W / W {c['painted_W_over_W']} -> {c['verdict']}" + (": " + "; ".join(c["fails"]) if c["fails"] else "")
                     + (" WARN " + "; ".join(c["warns"]) if c["warns"] else ""))
            if "iris" in c:
                i_ = c["iris"]
                line += ("\n      sculpted iris disc: " + (f"{'dish' if i_['disc_polarity'] == 1 else 'dome'}, centre ({i_['disc_cx']}, {i_['disc_cy']}) r {i_['disc_r']} mm (support {i_['disc_support']}, arc {i_['disc_arc']})"
                         + (f"; painted iris centre ({i_['paint_cx']}, {i_['paint_cy']}) r {i_['paint_r']}: centre off {i_['centre_off_mm']} mm, EDGE off {i_['edge_off_mm']} mm (left {i_['edge_off_left_mm']}, right {i_['edge_off_right_mm']})" if "paint_cx" in i_ else "")
                         if i_["disc_found"] else f"none (support {i_['disc_support']}, arc {i_['disc_arc']})"))
        print(line)
        pics.append(debug_image(t, L, check=c))
        if a.out:
            Path(a.out).mkdir(parents=True, exist_ok=True)
            m = np.zeros(len(F), bool); m[t["faces"]] = True
            np.save(Path(a.out) / f"{who}_eye_open_{k}_faces.npy", m)
    if a.out:
        from PIL import Image
        (Path(a.out) / f"{who}_eye_open.json").write_text(json.dumps(res, indent=1))
        if pics:
            w = max(p.shape[1] for p in pics)
            Image.fromarray(np.concatenate([np.pad(p, ((0, 0), (0, w - p.shape[1]), (0, 0))) for p in pics], 0)).save(
                Path(a.out) / f"{who}_eye_open.png")
    return nf, nu


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("npz"); ap.add_argument("frames"); ap.add_argument("who")
    ap.add_argument("--exclude"); ap.add_argument("--out"); ap.add_argument("--check", action="store_true")
    ap.add_argument("--labels", default="0,1,2"); ap.add_argument("--eye-labels", default=None)
    ap.add_argument("--margin", type=float, default=0.10); ap.add_argument("--max-skin", type=float, default=0.15)
    ap.add_argument("--max-white", type=float, default=0.15); ap.add_argument("--pid", type=int, default=None)
    ap.add_argument("--fail-white", action="store_true", help="white on the lids is a FAIL (default: WARN; always a FAIL when the sculpt has iris discs)")
    ap.add_argument("--no-disc", action="store_true", help="skip the sculpted iris disc check")
    ap.add_argument("--disc-info", action="store_true", help="report the iris disc result as INFO only (eyes the owner approved as painted, e.g. the couple bust groom)")
    ap.add_argument("--fail-dome", action="store_true", help="a painted iris off a DOME disc is a FAIL too (default: WARN)")
    ap.add_argument("--style", default="semi_real", help="pixar: report only (sculpted iris discs break the trace)")
    ap.add_argument("--param", action="append", default=[], help="trace constant, e.g. --param TOL2=0.10 (see P0)")
    a = ap.parse_args(argv)
    prm = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.param}
    SK, BK, WH = (int(x) for x in a.labels.split(","))
    EL = tuple(int(x) for x in a.eye_labels.split(",")) if a.eye_labels else (BK, WH)
    V, F, L, z = load_mesh(a.npz)
    if a.frames == "auto":
        frs = auto_frames(a.npz)
        if a.out:
            Path(a.out).mkdir(parents=True, exist_ok=True); (Path(a.out) / "frames_auto.json").write_text(json.dumps(frs, indent=1))
    else:
        frs = json.load(open(a.frames))
    whos = list(frs) if a.who == "all" else [a.who]
    keep = np.ones(len(F), bool)
    if "person" in z.files and a.pid is not None:
        keep &= z["person"] == a.pid
    if a.exclude:
        keep &= ~np.load(a.exclude).astype(bool)
    cent = V[F].mean(1)
    nf = 0; nu = 0
    for who in whos:
        f_, u_ = _one_person(a, who, frs[who], V, F, L, keep, cent, prm, SK, WH, EL, BK)
        nf += f_; nu += u_
    if a.check:
        print(f"  => {'FAIL' if nf else ('UNSURE' if nu else 'PASS')} ({nf} eye(s) failing, {nu} unsure)")
    return 1 if (a.check and nf) else 0


if __name__ == "__main__":
    sys.exit(main())
