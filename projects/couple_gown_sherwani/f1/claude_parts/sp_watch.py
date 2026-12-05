"""Small parts: a wrist watch traced on the sculpt with no colour seed (the fast pass paints the whole watch black).
  1. frame: area normal round the anchor; height map along it (100 px/mm); concavity image.
  2. case centre: circle search (Hough on the concavity image) for the dial's foot ring near the anchor, then the
     ring fits of r6 s_g7 (rays from the centre, robust ellipse refit): dial ellipse (bezel's inner foot) and case
     outline (watershed to the case's foot crease + robust ellipse).
  3. the frame is refitted on the bezel ring (normal = area normal of the ring faces, centre = ring centre) and the
     fits are repeated.
  4. paint (r6 s_g7 steps A, B, C): case gold (projected outline + height above the strap), dial floor black, strap
     black snapped to its sculpted edges (label watershed, two views, best-view ownership), specks < 0.15 mm2.
run(d, feat, log) -> d, info"""
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import r6, hmap, relief
import watch_lib as W


def circle_search(crb, cx0, cy0, rad, r0, r1, step=3):
    """centre (px) and radius maximising the mean concavity along a circle, centres within rad px of (cx0, cy0)."""
    ang = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    rs = np.arange(r0, r1, 2.0)
    best = (-1, cx0, cy0, rs[0])
    for cy in np.arange(cy0 - rad, cy0 + rad + 1, step):
        for cx in np.arange(cx0 - rad, cx0 + rad + 1, step):
            if (cx - cx0) ** 2 + (cy - cy0) ** 2 > rad * rad:
                continue
            X = cx + rs[:, None] * np.cos(ang)[None]; Y = cy + rs[:, None] * np.sin(ang)[None]
            v = ndi.map_coordinates(crb, [Y.ravel(), X.ravel()], order=1, mode="constant").reshape(X.shape)
            # a ring is strong ALL round: use a low percentile over the angle, not the mean
            s = np.percentile(np.minimum(v, 15), 30, axis=1)
            k = int(np.argmax(s))
            if s[k] > best[0]:
                best = (float(s[k]), cx, cy, rs[k])
    return best


def fit(d, c, n, log, half=W.HALF, ppm=W.PPM, search_mm=0.6, r_mm=(1.0, 1.6)):
    pr, sel = W.proj(d, c, n, half)
    ok = pr.ids >= 0
    crb = W.crease_img(pr)
    cxy = pr.W / 2.0
    sc, cx, cy, rr = circle_search(crb, cxy, cxy, int(search_mm * ppm), r_mm[0] * ppm, r_mm[1] * ppm)
    e_in, q_in = W.ring_fit(crb, 0.85 * rr, 1.25 * rr, cx, cy)
    rin = np.mean(e_in[1]) / 2
    e_out, q_out = W.ring_fit(crb, rin * 1.12, rin * 1.75, *e_in[0])
    B_dial = W.ell_mask(crb.shape, e_in)
    mk = np.zeros(crb.shape, np.int32)
    mk[~W.ell_mask(crb.shape, e_out, 0.2 * ppm) | ~ok] = 1
    mk[W.ell_mask(crb.shape, e_in, 0.15 * ppm)] = 2
    B_ws = ndi.binary_fill_holes(watershed(crb, mk) == 2)
    e_case, q_case = W.ell_robust(B_ws)
    B_case = W.ell_mask(crb.shape, e_case)
    info = dict(search_score=round(sc, 2), dial_mm=[round(x / ppm, 3) for x in e_in[1]],
                case_mm=[round(x / ppm, 3) for x in e_case[1]], ring_inliers=[round(q_in, 2), round(q_out, 2), round(q_case, 2)],
                centre_shift_mm=round(float(np.hypot(e_in[0][0] - cxy, e_in[0][1] - cxy)) / ppm, 3))
    return pr, sel, crb, e_in, e_case, B_dial, B_case, B_ws, info


def run(d, feat, log=print, dbg=None):
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1)
    c = np.asarray(feat["at"], float)
    n = relief.frame_normal(V, F, r6.ball(V, F, c, feat.get("normal_r", 1.8), cen))
    rep = {}
    pr, sel, crb, e_in, e_case, B_dial, B_case, B_ws, info = fit(d, c, n, log, r_mm=feat.get("dial_r_mm", (1.0, 1.6)))
    rep["fit0"] = info
    # refit the frame on the bezel ring (between the dial and the case outline), then fit again in that frame
    ringpx = B_case & ~B_dial & (pr.ids >= 0)
    rf = np.zeros(len(F), bool); rf[np.unique(pr.ids[ringpx])] = True
    n = relief.frame_normal(V, F, rf)
    cyx = np.argwhere(B_dial).mean(0)
    P = pr.P[int(round(cyx[0])), int(round(cyx[1]))]
    c = P if np.isfinite(P).all() else cen[rf].mean(0)
    r0 = np.mean(e_in[1]) / 2 / W.PPM
    pr, sel, crb, e_in, e_case, B_dial, B_case, B_ws, info = fit(d, c, n, log, search_mm=0.3, r_mm=(0.88 * r0, 1.12 * r0))
    rep["fit"] = info; rep["centre"] = [round(float(x), 3) for x in c]; rep["normal"] = [round(float(x), 3) for x in n]
    edge = B_case & ~ndi.binary_erosion(B_case)
    wid = ndi.distance_transform_edt(~B_dial)[edge] / W.PPM
    rep["bezel_width_mm_min_med"] = [round(float(np.percentile(wid, 2)), 3), round(float(np.median(wid)), 3)]
    log(f"    watch {feat['id']}: {rep}")
    if feat.get("dbg"):
        v = cv2.cvtColor(np.clip(crb * 30, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        hmap.contour(v, B_ws, (255, 120, 0), 1); hmap.contour(v, B_case, (0, 200, 255), 1); hmap.contour(v, B_dial, (0, 0, 255), 1)
        cv2.imwrite(feat["dbg"], v)
    ok = pr.ids >= 0
    free = sel & ~d["protect"] & ~d["cap"]
    gold0 = r6.ball(V, F, c, 3.0, cen) & (L == r6.GOLD)
    # A case: gold inside the case outline (the wall decided by its height above the strap)
    base = hmap.biharm(pr.H, ndi.binary_dilation(B_case, iterations=30) & ok)
    d, a = relief.paint_h(d, pr, B_case, base, r6.GOLD, r6.BLACK, free, W.PPM, t0=0.08, m_out=0.03, m_in=0.0,
                          out_faces=gold0 & free, log=log)
    rep["A_faces_added"] = a
    # B dial: the recess floor black
    V, F, L = d["v"], d["f"], d["l"]
    pr, sel = W.proj(d, c, n)
    plane = W.plane_fit(pr.H, ndi.binary_erosion(B_dial, iterations=15) & np.isfinite(pr.H))
    may = sel & (L == r6.GOLD) & ~d["protect"] & ~d["cap"]
    d, a = relief.paint_h(d, pr, B_dial, plane, r6.BLACK, r6.GOLD, may, W.PPM, t0=0.10, m_out=0.0, m_in=0.15,
                          ring_mm=0.3, flip=True, log=log)
    rep["B_faces_added"] = a
    # C strap on its sculpted edges (two views)
    if feat.get("strap", True):
        for tilt in W.STRAP_TILTS:
            d, rc = W.strap(d, c, n, e_case if tilt == 0 else None, tilt, log=log, dbg=None)
            rep.update({f"{k}_t{tilt}": v for k, v in rc.items()})
    return d, rep
