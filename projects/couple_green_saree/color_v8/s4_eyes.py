"""color_v8 s4 eyes (stage 4, owner 2026-12-14 "on what based is this colored? Eye eyebrows lashes ... all left out";
coordinator: CLAY IS THE TARGET).  PROVEN C2c idea (docs/ANIME_METHOD.md) on a semi-real eye + C3 iris:
per eye, a height map along the head normal (embree rays, PPM px/mm, centred on the iris point of work/frames.json):
  1. EYEBALL: sphere fitted (least squares, 4 trimming rounds) to the map surface near the iris centre, then grown:
     the opening O = on-sphere pixels (|dist - r| < TOL) connected to the centre (the clay lid opening);
  2. WHITE = O, contour smoothed (SIG_W mm); hidden faces: white only when on the sphere (within TOL) and inside O grown
     0.35 mm (the ball under the lid edge); white OFF the sphere -> skin / lash black (the side-view WINGS);
  3. IRIS (C3): diameter = 0.58 x opening height + 0.4 mm (opening < 1.8 mm), centred on the opening (same gaze both
     eyes), raised IRIS_UP x height so the upper lid clips it, clipped by O; smooth circle (conforming cut);
  4. LASH = the clay upper-lid object: watershed on the crease map from a seed band just above O (above the corner
     line) to the lid crease, at most LIDMAX mm above O, contour smoothed (SIG_L mm), >= 0.42 mm wide;
     the lower lid stays skin.  Old lash black / white outside the new objects (within the eye zone) -> skin.
Conforming cuts (face_trace.cut_split) at the zero level of each 2D signed distance (visible vertices only).
Only skin / black / white faces of this person within ZONE mm of the iris change; glasses frame never.
usage: s4_eyes.py in.npz out.npz [who ...]  (env S4E_PROBE=1: maps only)  -> work/s4_eyes.json, renders/s4probe/eye_*.png"""
import sys, json, os
from pathlib import Path
H0 = Path(__file__).resolve().parent
sys.path.insert(0, str(H0))
import numpy as np, v8
import cv2, trimesh
from scipy import ndimage as ndi
from scipy.ndimage import map_coordinates
from skimage.segmentation import watershed
from face_trace import cut_split

PPM = 80
TOL = float(os.environ.get("S4E_TOL", "0.12")); SIG_W = 0.10; SIG_L = 0.20; LIDMAX = float(os.environ.get("S4E_LIDMAX", "0.95"))
# r7 occlusion rule OFF (S4E_OCC 99): 0.06 made jagged teeth at her L outer corner and did not close the R wedge (REJECTED)
OCC = float(os.environ.get("S4E_OCC", "99")); STRICT_R = float(os.environ.get("S4E_STRICT_R", "0.05")); TWL = float(os.environ.get("S4E_TWL", "0.06")); OWG = float(os.environ.get("S4E_OWG", "0.0")); CORNER_DN = float(os.environ.get("S4E_CORNER_DN", "0.03")); CORNER_R = float(os.environ.get("S4E_CORNER_R", "0.40")); CLOSE_T = float(os.environ.get("S4E_CLOSE_T", "0")); LIDLAT = float(os.environ.get("S4E_LIDLAT", "1.8")); IRIS_UP = float(os.environ.get("S4E_IRIS_UP", "0.12")); WMIN = 0.42; ZONE = 2.9; VIS = 0.06
HA, HB = 2.9, 2.3
TW = float(os.environ.get("S4E_TW", "0.08")); OGROW = float(os.environ.get("S4E_OGROW", "0.30"))
TCORE = float(os.environ.get("S4E_TCORE", "0.05")); TOUT = float(os.environ.get("S4E_TOUT", "0.20")); ABOVE_DN = 0.10
PROBE = os.environ.get("S4E_PROBE") == "1"
z = dict(np.load(sys.argv[1])); OUT = sys.argv[2]; WHO = sys.argv[3:] or ["bride"]
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent", "s4frame") if k in z]
# his glasses frame (f2 thickness mask on final.npz, carried through every s4 cut as the face array "s4frame")
GLf = lambda: z["s4frame"].astype(bool) if "s4frame" in z else np.zeros(len(F), bool)
GL = GLf()
FRJ = json.load(open(H0 / "work/frames.json"))
rep = {}


def fit_sphere(P):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P * P).sum(1)
    x, *_ = np.linalg.lstsq(A, b, rcond=None)
    ctr = x[:3]; return ctr, float(np.sqrt(max(x[3] + ctr @ ctr, 1e-9)))


def sdf(M):
    return (ndi.distance_transform_edt(~M) - ndi.distance_transform_edt(M)) / PPM


def smooth_mask(M, sig_mm):
    cn, _ = cv2.findContours(M.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = np.zeros(M.shape, np.uint8)
    for c in cn:
        if len(c) < 8:
            continue
        c = c[:, 0, :].astype(float)
        cs = np.stack([ndi.gaussian_filter1d(c[:, i], sig_mm * PPM, mode="wrap") for i in range(2)], 1)
        cv2.fillPoly(out, [np.round(cs * 8).astype(np.int32)], 1, shift=3)
    return out.astype(bool)


def norm8(x):
    x = np.nan_to_num(x, nan=np.nanmin(x)); return ((x - x.min()) / max(x.max() - x.min(), 1e-9) * 255).astype(np.uint8)


for who in WHO:
    pid = 0 if who == "groom" else 1
    h = v8.heads()[who]; o = np.asarray(h["origin"]); R = np.asarray(h["right"]); U = np.asarray(h["up"]); N = np.asarray(h["normal"])
    for side in ("eye_l_3d", "eye_r_3d"):
        e = np.asarray(FRJ[who][side])
        c = V[F].mean(1)
        GL = GLf()
        near = (np.linalg.norm(c - e, axis=1) < 6.5) & (per == pid) & ~GL     # the eye seen THROUGH the frame
        sub = np.flatnonzero(near)
        tm = trimesh.Trimesh(V, F[sub], process=False)
        W_, H_ = int(2 * HA * PPM), int(2 * HB * PPM)
        aa = (np.arange(W_) + 0.5) / PPM - HA; bb = HB - (np.arange(H_) + 0.5) / PPM
        A, B = np.meshgrid(aa, bb)
        org = e + A.ravel()[:, None] * R + B.ravel()[:, None] * U + N * 6
        loc, ri, ti = tm.ray.intersects_location(org, np.tile(-N, (len(org), 1)), multiple_hits=False)
        Hm = np.full(len(org), np.nan); Hm[ri] = (loc - e) @ N
        P3 = np.full((len(org), 3), np.nan); P3[ri] = loc
        Fid = np.full(len(org), -1); Fid[ri] = sub[ti]
        Hm = Hm.reshape(H_, W_); Fid = Fid.reshape(H_, W_); P3 = P3.reshape(H_, W_, 3)
        ok = Fid >= 0; fidc = np.maximum(Fid, 0)
        Lim = np.where(ok, L[fidc], -1)
        GLm = ok & GL[fidc] if len(GL) == len(F) else np.zeros_like(ok)
        ci, cj = int(HB * PPM), int(HA * PPM)
        # 1. eyeball sphere: seed = ellipse round the iris point (+-0.8 u, +-0.3 v mm), trimmed fit, then grown
        rr2 = (A / 0.8) ** 2 + (B / 0.3) ** 2
        seed = ok & (rr2 < 1)
        P = P3[seed]
        for it in range(4):
            ctr, rad = fit_sphere(P)
            d = np.abs(np.linalg.norm(P - ctr, axis=1) - rad)
            P = P[d < max(np.percentile(d, 80), 0.02)]
        dist = np.where(ok, np.linalg.norm(np.nan_to_num(P3) - ctr, axis=2) - rad, np.nan)
        for it in range(2):   # refit on the grown on-sphere component
            on = ok & (np.abs(np.nan_to_num(dist, nan=9)) < TOL)
            lb, _ = ndi.label(on); O = lb == lb[ci, cj] if lb[ci, cj] else on & (rr2 < 1)
            ctr, rad = fit_sphere(P3[O])
            dist = np.where(ok, np.linalg.norm(np.nan_to_num(P3) - ctr, axis=2) - rad, np.nan)
        on = ok & (np.abs(np.nan_to_num(dist, nan=9)) < TOL)
        lb, _ = ndi.label(on); O = lb == lb[ci, cj]
        resid = float(np.sqrt(np.mean(dist[O] ** 2)))
        # C5 min-cut: the opening edge = the lid-margin crease between the ball core (|d| < TCORE) and the lids
        # (d > TOUT): watershed on the crease map (a plain |d| < TOL threshold crept onto the flat lower lid)
        Hf0 = np.where(ok, Hm, np.nanmin(Hm)); cr0 = ndi.laplace(ndi.gaussian_filter(Hf0, 0.04 * PPM))
        core = ok & (np.abs(np.nan_to_num(dist, nan=9)) < TCORE)
        lb, _ = ndi.label(core); core = (lb == lb[ci, cj]) if lb[ci, cj] else core & (rr2 < 1)
        core = ndi.binary_erosion(core, iterations=int(0.05 * PPM))
        outm = ~ok | (np.nan_to_num(dist, nan=9) > TOUT) | (np.nan_to_num(dist, nan=-9) < -TOUT)
        mk0 = np.zeros(Hm.shape, np.int32); mk0[outm] = 1; mk0[core & ~outm] = 2
        O = (watershed(-np.clip(cr0, None, 1) * -1, mk0) == 2) & O
        O = ndi.binary_fill_holes(ndi.binary_opening(O, iterations=2))
        lb, k = ndi.label(O); O = lb == 1 + int(np.argmax(ndi.sum(O, lb, range(1, k + 1)))) if k else O
        O_ws = smooth_mask(O, SIG_W) & ok & ~GLm      # 4b: the crease-traced opening BEFORE the convex hull (lower-lid crease)
        # an eye opening is an almond: convex hull of the traced opening, kept on the ball (|d| < TOUT)
        from skimage.morphology import convex_hull_image
        O = convex_hull_image(O) & ok & (np.abs(np.nan_to_num(dist, nan=9)) < TOUT)
        lb, k = ndi.label(O); O = lb == 1 + int(np.argmax(ndi.sum(O, lb, range(1, k + 1)))) if k else O
        O = smooth_mask(O, SIG_W) & ok & ~GLm
        ys, xs = np.nonzero(O)
        uO = (xs + 0.5) / PPM - HA; vO = HB - (ys + 0.5) / PPM
        u0, u1 = uO.min(), uO.max()
        # opening height at each column, its mid-curve; corner points
        colv = {}
        for x_ in np.unique(xs):
            yy = ys[xs == x_]; colv[x_] = (yy.min(), yy.max())
        hgt = np.array([(b_ - a_ + 1) / PPM for a_, b_ in colv.values()])
        Hop = float(hgt.max())
        jc = int(np.round(np.average(xs)))                     # opening centre column (u-centroid of O)
        top, bot = colv.get(jc, (ys.min(), ys.max()))
        # corner line: through the leftmost / rightmost opening points
        xl, xr = xs.min(), xs.max()
        yl, yr = ys[xs == xl].mean(), ys[xs == xr].mean()
        I_, J_ = np.mgrid[0:H_, 0:W_]
        yline = yl + (J_ - xl) * (yr - yl) / max(xr - xl, 1)
        above = I_ < yline + ABOVE_DN * PPM                                     # image rows grow downwards
        # 3. iris (C3)
        dia = (0.58 * Hop + 0.4) if Hop < 1.8 else 0.8 * Hop
        icy = (top + bot) / 2 - IRIS_UP * Hop * PPM; icx = float(jc)
        IR = ((I_ - icy) ** 2 + (J_ - icx) ** 2) <= (dia / 2 * PPM) ** 2
        IR &= O
        # 4. lash = clay upper-lid object (watershed on crease from a seed band above O to the lid crease)
        Hf = np.where(ok, Hm, np.nanmin(Hm))
        Hs = ndi.gaussian_filter(Hf, 0.05 * PPM); cr = ndi.laplace(Hs)          # concave valley = positive
        dO = ndi.distance_transform_edt(~O) / PPM
        # r4: the clay lid runs on PAST the opening corners (her outer lid tails, 1-1.5 mm): the lash zone reaches
        #     LIDMAX above the opening and LIDLAT beyond its corners; seeds above the corner line = lid (2), seeds
        #     below it = lower lid (1); the crease watershed decides the corner tails (no straight "above" cut)
        beyond = (J_ < xl) | (J_ > xr)
        lim = np.where(beyond, LIDLAT, LIDMAX)
        ring = (~O) & (dO > 0.04) & (dO < 0.16) & ok & ~GLm
        seedL = ring & (I_ < yline - 0.05 * PPM) & ~beyond
        seedLow = ring & (I_ > yline + 0.05 * PPM) & ~beyond
        lid_zone = (dO < lim) & ok & ~O & ~GLm
        mk = np.zeros((H_, W_), np.int32); mk[~lid_zone] = 1; mk[seedLow] = 1; mk[seedL] = 2
        Wl = watershed(np.clip(cr, -1, None), mk) == 2
        Wl = ndi.binary_fill_holes(Wl | (ndi.binary_dilation(O, iterations=2) & ~O & above & ~beyond)) & ~O
        Wl = ndi.binary_opening(Wl, iterations=2)
        lb, k = ndi.label(Wl); Wl = lb == 1 + int(np.argmax(ndi.sum(Wl, lb, range(1, k + 1)))) if k else Wl
        LASH = smooth_mask(Wl | O, SIG_L) & ~O & ~GLm & lid_zone
        # minimum width WMIN: grow the lash band from the opening edge to >= WMIN where the clay lid is thinner
        bandmin = (dO <= WMIN) & above & ~O & ok & ~GLm & (np.abs(J_ - (xl + xr) / 2) < (xr - xl) / 2 * 0.92)
        LASH |= bandmin & lid_zone
        LASH = smooth_mask(LASH | O, SIG_L) & ~O & ~GLm & lid_zone
        # 4b: no lash BELOW the corner line beyond the opening corners (the black flick under her lid end)
        LASH &= ~(((J_ < xl) | (J_ > xr)) & (I_ > yline + CORNER_DN * PPM))
        # 4b: at the two opening corners the smoothing of (lid | O) filled the notch between the lid end and the
        #     corner with black (a flick under the lid end): there, keep only the traced clay lid (Wl grown 0.05 mm)
        nearc = (np.hypot(I_ - yl, J_ - xl) < CORNER_R * PPM) | (np.hypot(I_ - yr, J_ - xr) < CORNER_R * PPM)
        LASH &= ~nearc | ndi.binary_dilation(Wl, iterations=max(1, int(0.05 * PPM)))
        # 4b: close skin notches in the lash TAIL (beyond the corners, above the corner line): her R outer-corner gap
        if CLOSE_T > 0:
            rr = max(1, int(round(CLOSE_T * PPM))); yy, xx = np.mgrid[-rr:rr + 1, -rr:rr + 1]
            clo = ndi.binary_closing(LASH, structure=(xx ** 2 + yy ** 2) <= rr * rr, iterations=1)
            LASH |= clo & ((J_ < xl) | (J_ > xr)) & (I_ <= yline + CORNER_DN * PPM) & lid_zone & ~O & ~GLm
        lb, k = ndi.label(LASH); LASH = lb == 1 + int(np.argmax(ndi.sum(LASH, lb, range(1, k + 1)))) if k else LASH
        r_ = dict(sphere_r=round(rad, 3), sphere_resid=round(resid, 4), opening_h=round(Hop, 3),
                  opening_w=round(float(u1 - u0), 3), iris_d=round(dia, 3), iris_cu=round(icx / PPM - HA, 3),
                  open_mm2=round(float(O.sum()) / PPM ** 2, 3), lash_mm2=round(float(LASH.sum()) / PPM ** 2, 3),
                  old_white_mm2=round(float((Lim == v8.WHITE).sum()) / PPM ** 2, 3))
        # picture
        tl = []
        for img in (Hm, np.clip(np.nan_to_num(dist, nan=1), -0.3, 0.6), np.clip(cr, -0.02, 0.05)):
            im = cv2.cvtColor(norm8(img), cv2.COLOR_GRAY2BGR)
            for mk_, col in ((Lim == v8.WHITE, (0, 0, 255)), (O, (255, 255, 0)), (IR, (0, 200, 0)), (LASH, (255, 0, 255)), (O_ws, (0, 140, 255)), (ok & (np.nan_to_num(dist, nan=9) < TWL) & (np.nan_to_num(dist, nan=-9) > -TWL), (255, 120, 0))):
                cn2, _ = cv2.findContours(mk_.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                cv2.drawContours(im, cn2, -1, col, 1)
            tl.append(im)
        (H0 / "renders/s4probe").mkdir(exist_ok=True)
        cv2.imwrite(str(H0 / f"renders/s4probe/eye_{who}_{side[:5]}.png"), np.vstack(tl))
        rep[f"{who}_{side}"] = r_; print(who, side, r_, flush=True)
        if PROBE:
            continue
        # ---- r2: 3D fields on EVERY zone vertex (front-visibility left triangle-level teeth on the lid walls):
        #   white = on the ball (sphere distance d < TW) AND inside the opening grown OGROW (projected): the lid margin
        #           is the iso-line d = TW on the lid wall (smooth in 3D);
        #   iris  = projected disc AND white;  lash = projected clay lid object (2D sdf), not white.
        sdL, sdO, sdI = sdf(LASH), sdf(O), sdf(((I_ - icy) ** 2 + (J_ - icx) ** 2) <= (dia / 2 * PPM) ** 2)
        sdOw = sdf(O_ws | (O & above))      # 4b: below the corner line the white stops at the crease (watershed), above it the lash covers

        def fields(V, F):
            c = V[F].mean(1)
            zf = (np.linalg.norm(c - e, axis=1) < ZONE) & (per == pid)
            vs = np.unique(F[zf]); q = V[vs] - e
            pi_, pj_ = (HB - q @ U) * PPM - 0.5, (q @ R + HA) * PPM - 0.5
            g = lambda M: map_coordinates(M, [pi_, pj_], order=1, mode="nearest")
            dv = np.linalg.norm(V[vs] - ctr, axis=1) - rad
            gO = g(sdO)
            # r3: inside the traced opening always white (a poor sphere fit -- his R eye r 2.37 -- cut ragged holes);
            # outside it white only ON the ball within OGROW (the ball under the lid edges); iris = projected disc in O
            fW = np.minimum(np.maximum(dv - TW, gO - OGROW), gO)
            if resid < STRICT_R:
                # 4b (coordinator): a GOOD sphere fit -> white ONLY on the ball (no "inside O always white"): the
                # sculpted lower-lid rim rises off the sphere and stays skin; the iso-line dv = TWL is the crease
                fW = np.maximum(dv - TWL, np.maximum(gO - OGROW, g(sdOw) - OWG))
            return vs, dict(white=fW, iris=np.maximum(g(sdI), gO), lash=g(sdL))
        for nm in ("white", "iris", "lash"):
            vs, fl = fields(V, F)
            s = np.full(len(V), np.nan); s[vs] = fl[nm]
            s[np.unique(F[GLf()])] = np.nan          # never cut the frame
            extra = [L, per, prot] + [z[k].astype(np.int64) for k in akeys]
            V, F, outa, ncut = cut_split(V, F, s, extra)
            L, per, prot = outa[0], outa[1].astype(np.int64), outa[2].astype(bool)
            for kk, arr in zip(akeys, outa[3:]):
                z[kk] = arr
            r_[f"cut_{nm}"] = int(ncut)
        GL = GLf()
        # ---- labels (face = mean of its vertex fields; cut vertices sit on 0) ----
        c = V[F].mean(1)
        vs, fl = fields(V, F)
        fv = {k: np.full(len(V), np.nan) for k in fl}
        for k in fl:
            fv[k][vs] = fl[k]
        ff = {k: np.where(np.isfinite(fv[k][F]).all(1), fv[k][F].mean(1), np.nan) for k in fv}
        zf = (np.linalg.norm(c - e, axis=1) < ZONE) & (per == pid) & np.isin(L, [v8.SKIN, v8.BLACK, v8.WHITE]) & np.isfinite(ff["white"]) & ~GL
        q = c - e; pi_, pj_ = (HB - q @ U) * PPM - 0.5, (q @ R + HA) * PPM - 0.5
        samp = lambda M: map_coordinates(M.astype(np.float32), [pi_, pj_], order=0, mode="nearest") > 0.5
        oldlash = (L == v8.BLACK) & prot & (q @ U < 1.25) & (q @ U > -1.6)   # old lash AND the old (bigger) iris below the clay opening
        own = zf & (samp(ndi.binary_dilation(O, iterations=int(OGROW * PPM))) | samp(LASH) | samp(lid_zone & (dO < LIDMAX)) | (L == v8.WHITE) | oldlash)
        newL = L.copy()
        newL[own] = v8.SKIN
        newL[own & (ff["lash"] < 0)] = v8.BLACK
        newL[own & (ff["white"] < 0)] = v8.WHITE
        newL[own & (ff["iris"] < 0) & ((ff["white"] < 0) | (resid >= STRICT_R))] = v8.BLACK   # 4b: iris only on the white ball
        # r4: the UNDERSIDE of the clay lid (faces looking down, off the ball): along the margin it projects inside the
        #     opening (was white), at the corners just outside the lash mask (was a skin loop under the lid tails) ->
        #     black: it is the lid object
        fnr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        fnr /= np.maximum(np.linalg.norm(fnr, axis=1, keepdims=True), 1e-12)
        dSf = np.abs(np.linalg.norm(c - ctr, axis=1) - rad)
        gOf = map_coordinates(sdO, [pi_, pj_], order=1, mode="nearest")
        # r5: ONLY beyond the opening corners, within 0.35 mm of the opening (r4 everywhere painted the down-facing
        #     serrations on the lid top: jagged teeth at yaw 0, REJECTED)
        under = (os.environ.get("S4E_R5", "0") == "1")   # 4b: r5 underside rule OFF (it made the flick under her L lid end)
        under = under & own & (dSf > 1.5 * TW) & ((fnr @ U) < -0.15) & (ff["lash"] < 0.30) & (newL != v8.BLACK) \
            & samp(((J_ < xl) | (J_ > xr)) & (dO < 0.35) & (I_ <= yline + CORNER_DN * PPM))   # r6: dO < LIDLAT (whole tails) REJECTED: jagged teeth on the skin above the tails
        # r7: OCCLUDED under the clay lid: a face lower (along the head normal) than the map surface at its pixel by
        #     > OCC mm, off the ball, whose pixel is in the lash mask grown 0.25 mm = the lid's underside / inner wall
        #     (the skin wedge under her lid tails seen at yaw 35-60).  Top-surface serrations are NOT occluded.
        Hn = np.where(ok, Hm, np.inf)
        hmap = map_coordinates(np.where(np.isfinite(Hn), Hn, -9.0), [pi_, pj_], order=0, mode="nearest")
        occl = (hmap - q @ N) > OCC
        LG = ndi.binary_dilation(LASH, iterations=max(1, int(0.25 * PPM)))
        under2 = own & occl & (dSf > 1.5 * TW) & samp(LG) & (newL == v8.SKIN)
        under |= under2
        newL[under] = v8.BLACK
        r_["lid_under_mm2"] = round(float((np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2)[under].sum()), 3)
        nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(nrm, axis=1) / 2
        r_["white_before_mm2"] = round(float(ar[zf & (L == v8.WHITE)].sum()), 3)
        r_["white_after_mm2"] = round(float(ar[zf & (newL == v8.WHITE)].sum()), 3)
        r_["lash_after_mm2"] = round(float(ar[own & (newL == v8.BLACK) & (ff["iris"] >= 0)].sum()), 3)
        r_["changed_mm2"] = round(float(ar[newL != L].sum()), 3)
        prot = prot | (own & np.isin(newL, [v8.BLACK, v8.WHITE]))
        L = newL
        print(who, side, {k: r_[k] for k in r_ if k.startswith(("cut", "white", "lash_after", "changed"))}, flush=True)
if not PROBE:
    z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
    np.savez(OUT, **z)
json.dump(rep, open(H0 / "work/s4_eyes.json", "w"), indent=1)
