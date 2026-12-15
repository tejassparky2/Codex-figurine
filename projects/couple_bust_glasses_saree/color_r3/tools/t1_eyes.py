"""r3 item 9: semi-real eyes on the CLAY opening, designed in the eye_rules raster (same camera, same interior), so the
design and the check read the same pixels.  Rules (SIMPLE_DEFAULT / port_r1g pg1-3, RULES 4.10):
  opening = clay eyeball interior (low-crease component round the eye point, eye_rules' own definition), filled,
            SDF-smoothed (SIG mm) -> white
  iris    = circle d = IRIS_F x W (W = clay width + 2 PAD, as eye_rules), centred on the opening's columns (same gaze
            both eyes), height placed so HIDE (17 %) of d sits under the upper lid -> black, clipped by the opening
  lash    = constant band LASH mm above the upper margin of the opening, over the opening's own columns (square ends),
            starting T0 mm inside the opening (no skin sliver) -> black
  lower lid and everything else that was black/white in the window (opening dilated by WIN mm) -> skin
Faces: majority of their pixels.  Occluders: faces more than FRONT mm in front of the eye point and the --exclude mask
(glasses frame) are never painted.
usage: t1_eyes.py IN.npz FRAMES.json WHO OUT.npz [--exclude mask.npy]   (env IRIS_F 0.45, HIDE 0.17, LASH 0.45 ...)"""
import sys, os, json, argparse
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
from face_trace import _ortho_raster, _crease_map  # noqa: E402

E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
IRIS_F, HIDE, LASH, T0 = E("IRIS_F", 0.45), E("HIDE", 0.17), E("LASH", 0.45), E("T0", 0.04)
SIG, WIN, PAD, FRONT, PPM, CT = E("SIG", 0.08), E("WIN", 1.0), E("PAD", 0.42), E("FRONT", 1.8), E("PPM", 80), E("CT", 1.0)
GROW = E("GROW", 0.0)            # mm to grow the clay opening (0 = the clay interior as eye_rules reads it)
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
prot = z.get("protect", np.zeros(len(F), bool)).astype(bool)
info, pics = {}, []
L0 = L.copy()
for k in ("l", "r"):
    e = np.asarray(fr.get(f"eye_{k}_3d", o + (-1 if k == "l" else 1) * 0.5 * D * R), float)
    sel = keep0 & (np.linalg.norm(C - e, axis=1) < 0.9 * D) & ((C - e) @ N < FRONT)
    fids = np.flatnonzero(sel)
    hu, hv = 0.55 * D, 0.32 * D
    hm, ids = _ortho_raster(V, F[fids], e, R, U, N, hu, hv, PPM)
    ok = ids >= 0; Hh, Ww = ids.shape
    lab = np.where(ok, L0[fids[np.maximum(ids, 0)]], -1)
    xs = (np.arange(Ww) + 0.5) / PPM - hu; ys = hv - (np.arange(Hh) + 0.5) / PPM
    cr = _crease_map(hm, PPM, 0.04)
    low = (cr < CT) & ok
    lb, _ = ndi.label(low); ci, cj = Hh // 2, Ww // 2
    if lb[ci, cj] == 0:
        _, ind = ndi.distance_transform_edt(lb == 0, return_indices=True); ci, cj = ind[0][ci, cj], ind[1][ci, cj]
    inter = ndi.binary_fill_holes(lb == lb[ci, cj])
    cols = np.flatnonzero(inter.any(0)); W = (cols.max() - cols.min() + 1) / PPM + 2 * PAD
    # smooth opening: Gaussian on the signed distance, optional growth
    # the clay interior here is only the cornea bump (eye_rules reads W from it): the opening is the convex hull of the
    # eye's white pieces (old lash / iris strokes split them) joined with the interior
    from skimage.morphology import convex_hull_image
    A2, B2 = np.meshgrid(xs, ys)
    wl, nw = ndi.label(lab == WH); keep = np.zeros_like(inter)
    for q in range(1, nw + 1):
        cm = wl == q
        if cm.sum() / PPM ** 2 > 0.005 and abs(A2[cm].mean()) < 0.3 * D and abs(B2[cm].mean()) < 0.12 * D:
            keep |= cm
    if os.environ.get("OPEN", "hull") == "hull":      # bride: clay opening = the almond under the sculpted lashes
        inter = convex_hull_image(keep | inter)
    # OPEN=clay (groom): the sculpted eyeball = eye_rules' interior + its pointed corners PAD mm past the tips
    # (eye_rules' W); white painted on the lids beyond it -> skin
    else:
        cc = np.flatnonzero(inter.any(0)); pts = np.zeros_like(inter)
        for j0, dj in ((cc.min(), -1), (cc.max(), 1)):
            r0 = int(round(np.flatnonzero(inter[:, j0]).mean())); j1 = int(np.clip(j0 + dj * PAD * PPM, 0, Ww - 1))
            pts[r0, j1] = True
        inter = convex_hull_image(inter | pts)
    sd = ndi.distance_transform_edt(~inter) - ndi.distance_transform_edt(inter)        # px, > 0 outside
    sd = ndi.gaussian_filter(sd.astype(np.float64), SIG * PPM)
    O = sd <= GROW * PPM
    O = ndi.binary_fill_holes(O); lo_, n_ = ndi.label(O)
    if n_ > 1:
        O = lo_ == 1 + int(np.argmax(ndi.sum(np.ones_like(lo_), lo_, range(1, n_ + 1))))
    oc = np.flatnonzero(O.any(0)); top = np.full(Ww, -1); bot = np.full(Ww, -1)
    for j in oc:
        r_ = np.flatnonzero(O[:, j]); top[j], bot[j] = r_.min(), r_.max()
    # iris
    d = IRIS_F * W; rpx = 0.5 * d * PPM
    cx = 0.5 * (oc.min() + oc.max())
    # gaze = the SCULPTED / painted iris: column of the largest old black blob inside the opening (lash excluded)
    ob, nb = ndi.label((lab == BK) & ndi.binary_erosion(O, iterations=int(0.12 * PPM)))
    if nb and os.environ.get("CENTRE", "0") != "1":
        big = ob == 1 + int(np.argmax(ndi.sum(np.ones_like(ob), ob, range(1, nb + 1))))
        if big.sum() / PPM ** 2 > 0.3:
            cx = float(np.flatnonzero(big.any(0)).mean())
    cx = float(np.clip(cx, oc.min() + rpx + 0.25 * PPM, oc.max() - rpx - 0.25 * PPM))   # white >= 0.25 mm both sides
    II, JJ = np.mgrid[0:Hh, 0:Ww]
    best = None
    for cy in np.arange(top[int(cx)] - rpx, bot[int(cx)] + 1, 0.5):
        circ = (II - cy) ** 2 + (JJ - cx) ** 2 <= rpx ** 2
        vis = circ & O
        if not vis.any():
            continue
        rr = np.flatnonzero(vis.any(1)); vh = (rr.max() - rr.min() + 1) / PPM
        hid = max(0.0, d - vh) / d
        hid_top = max(0.0, (top[int(cx)] - (cy - rpx)) / (2 * rpx))     # share of d above the upper margin
        sc = abs(hid_top - HIDE) + 2 * max(0.0, hid - hid_top - 0.05)   # mostly hidden at the TOP, little at the bottom
        if best is None or sc < best[0]:
            best = (sc, cy, hid)
    cy = best[1]; iris = ((II - cy) ** 2 + (JJ - cx) ** 2 <= rpx ** 2) & O
    # lash: band above the upper margin over the opening's columns
    sdo = ndi.distance_transform_edt(~O) / PPM - ndi.distance_transform_edt(O) / PPM
    above = np.zeros_like(O)
    for j in oc:
        above[:top[j] + int(round(T0 * PPM)) + 1, j] = True
    lash = above & (sdo <= LASH) & (sdo >= -T0)
    # trim the ends square: only columns of the opening
    lash[:, :oc.min()] = False; lash[:, oc.max() + 1:] = False
    design = np.full((Hh, Ww), -1)
    design[O] = WH; design[iris] = BK; design[lash] = BK
    window = ndi.binary_dilation(O, iterations=int(WIN * PPM)) & ok
    # faces: majority over their window pixels
    fi = fids[ids[window]]; dv = design[window]; dv = np.where(dv < 0, SK, dv)
    oldv = lab[window]
    dv = np.where((dv == SK) & ~np.isin(oldv, [BK, WH]), oldv, dv)     # only eye colours go back to skin
    uf, inv = np.unique(fi, return_inverse=True)
    cnt = np.zeros((len(uf), 3)); np.add.at(cnt, (inv.ravel(), np.clip(dv, 0, 2).ravel()), 1)
    newl = np.argmax(cnt, 1)
    m = ~prot[uf]
    L[uf[m]] = newl[m]
    info[k] = {"W_mm": round(W, 3), "iris_d_mm": round(d, 3), "opening_mm2": round(O.sum() / PPM ** 2, 3),
               "hidden_pct": round(100 * best[2], 1), "faces_changed": int((L[uf] != L0[uf]).sum())}
    vis = np.full((Hh, Ww, 3), 200, np.uint8); vis[lab == SK] = (230, 186, 168); vis[lab == BK] = (25, 25, 25); vis[lab == WH] = (250, 250, 250)
    vd = vis.copy(); vd[design == WH] = (250, 250, 250); vd[design == BK] = (25, 25, 25)
    vd[O ^ ndi.binary_erosion(O)] = (0, 160, 255)
    pics.append(np.concatenate([vis, vd], 1))
z["l"] = L.astype(z["l"].dtype)
np.savez(a_.out, **z)
Image.fromarray(np.concatenate(pics, 0)).save(a_.out.replace(".npz", "_design.png"))
json.dump(info, open(a_.out + ".json", "w"), indent=1); print(a_.who, json.dumps(info))
