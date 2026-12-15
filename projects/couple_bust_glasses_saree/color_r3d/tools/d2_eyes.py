"""r3d (owner: "eye white not following clay it still has skin color in eye"): OPEN=ridge = the WHOLE sculpted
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
    if OPEN == "ridge":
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
    eyes[k] = dict(e=e, fids=fids, ids=ids, ok=ok, lab=lab, O=O, oc=oc, top=top, bot=bot, cx=cx, H=H, shape=(Hh, Ww),
                   W=(oc.max() - oc.min() + 1) / PPM)
Hm = float(np.mean([v["H"] for v in eyes.values()]))
K = E("K", 0.8 if Hm >= 1.8 else 0.58)
LASH = E("LASH", 0.45)
r_mm = K * Hm; rpx = r_mm * PPM
info = {"H_mean_mm": round(Hm, 3), "K": K, "iris_r_mm": round(r_mm, 3), "lash_mm": LASH}
pics = []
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
    pics.append(np.concatenate([vis, vd], 1))
z["l"] = L.astype(z["l"].dtype)
np.savez(a_.out, **z)
Image.fromarray(np.concatenate(pics, 0)).save(a_.out.replace(".npz", "_design.png"))
json.dump(info, open(a_.out + ".json", "w"), indent=1); print(a_.who, json.dumps(info))
