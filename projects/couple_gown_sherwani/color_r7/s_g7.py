"""G7: the groom's watch (his left wrist).  r5u: gold ring off the sculpted bezel (ragged, wider at the bottom), strap
edges ragged on the hand.  The sculpt has: a round case whose bezel ring stands round a recessed dial (with a relief
figure), four lugs, a strap round the wrist, a crown at 6 o'clock.
Now, all traced in the watch's own frame (normal = area normal of the old gold ring):
  A case: outline = watershed on the concavity image from the dial out to the case's foot crease; gold, with the
    case's side wall decided by its height above the strap (relief.paint_h).
  B dial: ellipse fitted to the crease at the bezel's inner foot (rays from the centre); the recess floor is black
    (vertex less than t0 above the fitted dial plane, or deep inside the ellipse), the bezel's inner wall stays gold.
  C strap: label watershed on the concavity image (markers = the r5u black / skin / purple regions eroded), so the
    strap's edges sit on its sculpted edges; black with the strap's walls decided by height above the wrist.
usage: s_g7.py in_dir out_dir [A,B,C]"""
import sys, json
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import r6, hmap, relief

C0 = (37.0, -20.1, 50.3)       # the watch, from the r5u gold ring
HALF, PPM = 3.2, 100


def frame(d):
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1)
    g = r6.ball(V, F, C0, 2.5, cen) & (L == r6.GOLD)
    return cen[g].mean(0), relief.frame_normal(V, F, g), g


def proj(d, c, n, half=HALF, no_sleeve=False):
    """no_sleeve: leave the purple faces out of the map: seen along the case axis (which tilts 10 deg down) the
    sleeve's cuff hides the top of the case."""
    V, F = d["v"], d["f"]; cen = V[F].mean(1)
    sel = r6.ball(V, F, c, 2.3 * half, cen)
    if no_sleeve:
        sel = sel & (d["l"] != r6.PURPLE)
    return hmap.Proj(V, F, c, n, [0, 0, 1], half, PPM, sel), sel


def crease_img(pr):
    cr = hmap.crease(pr.H, PPM, 0.03)
    return cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 30).astype(np.float32), (0, 0), 1.5)


def ring_fit(crb, r0, r1, cx, cy, step=1.5):
    """ellipse through the strongest crease along rays from (cx, cy) between r0 and r1 px (robust refit)."""
    for _ in range(4):
        pts = []
        for a in np.radians(np.arange(0, 360, step)):
            r = np.arange(r0, r1, 0.5); x = cx + r * np.cos(a); y = cy + r * np.sin(a)
            v = ndi.map_coordinates(crb, [y, x], order=1); i = np.argmax(v); pts.append((x[i], y[i], v[i]))
        p = np.array(pts); r = np.hypot(p[:, 0] - cx, p[:, 1] - cy)
        k = (np.abs(r - np.median(r)) < 5) & (p[:, 2] > 3)
        e = cv2.fitEllipse(p[k, :2].astype(np.float32)); cx, cy = e[0]
    return e, float(k.mean())


def ell_mask(shape, e, grow_px=0.0):
    m = np.zeros(shape, np.uint8)
    (x, y), (w, h), a = e
    cv2.ellipse(m, ((x, y), (w + 2 * grow_px, h + 2 * grow_px), a), 1, -1)
    return m.astype(bool)


def ell_robust(mask, keep=0.75, tol=3.0):
    """ellipse fitted to the outline of mask, dropping the outline points that bulge off it (the case's foot crease
    is weak where the strap runs under the sleeve, so the watershed bulges there)."""
    cn, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    P = max(cn, key=len)[:, 0, :].astype(np.float32)
    k = np.ones(len(P), bool)
    for it in range(6):
        e = cv2.fitEllipse(P[k]); (x, y), (w, h), a = e
        t = np.radians(a); R = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
        q = (P - [x, y]) @ R.T; rr = np.hypot(q[:, 0] / (w / 2), q[:, 1] / (h / 2))
        res = (rr - 1) * (w + h) / 4
        k = np.abs(res) < (np.percentile(np.abs(res), keep * 100) if it < 2 else tol)
    return e, float(k.mean())


def plane_fit(H, M):
    yy, xx = np.nonzero(M); z = H[yy, xx]; k = np.isfinite(z)
    yy, xx, z = yy[k], xx[k], z[k]; A = np.c_[xx, yy, np.ones_like(xx)].astype(float)
    w = np.ones(len(z), bool)
    for _ in range(4):                       # the figure on the dial stands up: fit the floor (drop points above)
        cf, *_ = np.linalg.lstsq(A[w], z[w], rcond=None); res = z - A @ cf
        w = res < np.percentile(res[w], 60) + 0.02
    Y, X = np.mgrid[0:H.shape[0], 0:H.shape[1]]
    return cf[0] * X + cf[1] * Y + cf[2]


def run(d, steps="ABC", log=print, dbg=None):
    rep = {}
    c, n, gold0 = frame(d)
    pr, sel = proj(d, c, n)
    ok = pr.ids >= 0; lab = np.where(ok, d["l"][np.maximum(pr.ids, 0)], -1)
    crb = crease_img(pr)
    ring = ndi.binary_fill_holes(lab == r6.GOLD)
    cy, cx = np.argwhere(ring).mean(0)
    e_in, q_in = ring_fit(crb, 105, 160, cx, cy)
    e_out, q_out = ring_fit(crb, 158, 215, *e_in[0])
    rep["dial_ellipse_mm"] = [round(e_in[1][0] / PPM, 3), round(e_in[1][1] / PPM, 3)]
    rep["case_ellipse_mm"] = [round(e_out[1][0] / PPM, 3), round(e_out[1][1] / PPM, 3)]
    B_dial = ell_mask(crb.shape, e_in)
    # case outline: watershed between the dial (grown 0.15 mm) and outside the case ellipse (grown 0.2 mm)
    mk = np.zeros(crb.shape, np.int32)
    mk[~ell_mask(crb.shape, e_out, 20) | ~ok] = 1
    mk[ell_mask(crb.shape, e_in, 15)] = 2
    B_ws = ndi.binary_fill_holes(watershed(crb, mk) == 2)
    # projected along the case axis the case wall is a circle whatever the strap does under it: fit an ellipse to
    # the watershed outline, robust to the bulge where the foot crease is weak
    e_case, q_case = ell_robust(B_ws)
    B_case = ell_mask(crb.shape, e_case)
    rep["case_fit_inliers"] = round(q_case, 2)
    rep["case_ellipse_mm"] = [round(e_case[1][0] / PPM, 3), round(e_case[1][1] / PPM, 3)]
    rep["case_mm2"] = round(float(B_case.sum()) / PPM ** 2, 2); rep["dial_mm2"] = round(float(B_dial.sum()) / PPM ** 2, 2)
    # bezel width from the two outlines (distance from the dial ellipse to the case outline)
    edge = B_case & ~ndi.binary_erosion(B_case)
    wid = ndi.distance_transform_edt(~B_dial)[edge] / PPM
    rep["bezel_width_mm_min_med"] = [round(float(np.percentile(wid, 2)), 3), round(float(np.median(wid)), 3)]
    log(f"  watch: {rep}")
    if dbg:
        v = cv2.cvtColor(np.clip(crb * 30, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        hmap.contour(v, B_ws, (255, 120, 0), 1)
        hmap.contour(v, B_case, (0, 200, 255), 1); hmap.contour(v, B_dial, (0, 0, 255), 1)
        cv2.imwrite(dbg, v)
    V, F, L = d["v"], d["f"], d["l"]
    free = sel & ~d["protect"] & ~d["cap"]
    if "A" in steps:
        base = hmap.biharm(pr.H, ndi.binary_dilation(B_case, iterations=30) & ok)
        d, a = relief.paint_h(d, pr, B_case, base, r6.GOLD, r6.BLACK, free, PPM, t0=0.08, m_out=0.03, m_in=0.0,
                              out_faces=gold0 & free, log=log)
        rep["A_faces_added"] = a
    if "B" in steps:
        V, F, L = d["v"], d["f"], d["l"]
        pr, sel = proj(d, c, n)
        plane = plane_fit(pr.H, ndi.binary_erosion(B_dial, iterations=15) & np.isfinite(pr.H))
        may = sel & (L == r6.GOLD) & ~d["protect"] & ~d["cap"]
        d, a = relief.paint_h(d, pr, B_dial, plane, r6.BLACK, r6.GOLD, may, PPM, t0=0.10, m_out=0.0, m_in=0.15,
                              ring_mm=0.3, flip=True, log=log)
        rep["B_faces_added"] = a
    if "C" in steps:
        for tilt in STRAP_TILTS:
            d, rc = strap(d, c, n, e_case if tilt == 0 else None, tilt, log=log, dbg=dbg)
            rep.update({f"{k}_t{tilt}": v for k, v in rc.items()})
    return d, rep


def biharm_coarse(H, M, f=4):
    """thin-plate fill of a big mask at 1/f resolution (the base under a strap is smooth)."""
    Hs = cv2.resize(np.nan_to_num(H, nan=np.nanmedian(H)), None, fx=1 / f, fy=1 / f, interpolation=cv2.INTER_AREA)
    Ms = cv2.resize(M.astype(np.uint8), None, fx=1 / f, fy=1 / f, interpolation=cv2.INTER_NEAREST).astype(bool)
    Bs = hmap.biharm(Hs, Ms)
    return cv2.resize(Bs.astype(np.float32), (H.shape[1], H.shape[0]), interpolation=cv2.INTER_LINEAR)


HALF_C = 4.5
SMOOTH_STRAP = 0.12        # mm, blur of the strap mask
STRAP_TILTS = (0, -50)     # views (deg about z from the dial normal): front, and the strap's far end on the wrist


def rot_z(n, deg):
    t = np.radians(deg); up = np.array([0, 0, 1.0])
    return n * np.cos(t) + np.cross(up, n) * np.sin(t) + up * (up @ n) * (1 - np.cos(t))


def strap(d, c, n, e_case, tilt=0, log=print, dbg=None):
    """strap edges on the sculpt: label watershed on the concavity image (markers = current black / skin / purple
    eroded 0.2 mm, the case fixed), then the strap (and lugs) black with its walls decided by height above the wrist."""
    rep = {}
    pr, sel = proj(d, c, rot_z(n, tilt), HALF_C)
    ok = pr.ids >= 0; lab = np.where(ok, d["l"][np.maximum(pr.ids, 0)], -1)
    if e_case is not None:
        sh = (pr.W - int(round(2 * HALF * PPM))) / 2
        (x, y), ax, a = e_case; B_case = ell_mask((pr.W, pr.W), ((x + sh, y + sh), ax, a))
    else:                                   # another view: the case = the gold (bezel + wall) with what it encloses
        B_case = ndi.binary_fill_holes(ndi.binary_dilation(lab == r6.GOLD, iterations=2))
    crb = crease_img(pr)
    er = int(0.2 * PPM)
    mk = np.zeros(lab.shape, np.int32)
    for k, cl in ((1, r6.SKIN), (2, r6.BLACK), (3, r6.PURPLE)):
        mk[ndi.binary_erosion(lab == cl, iterations=er) & ~B_case] = k
    mk[B_case] = 4; mk[~ok] = 5
    ws = watershed(crb, mk)
    B0 = ws == 2
    # where the crease is weak the watershed line follows the r5u paint (teeth ~0.1-0.2 mm): smooth the strap outline
    # (curvature flow: blur the mask, threshold), the case stays fixed
    B = (ndi.gaussian_filter(B0.astype(np.float32), SMOOTH_STRAP * PPM) > 0.5) & ~B_case
    rep["strap_smooth_changed_mm2"] = round(float((B != B0).sum()) / PPM ** 2, 3)
    cls = (ws == 1) | (ws == 3)
    _, (iy, ix) = ndi.distance_transform_edt(~cls, return_indices=True)
    near = ws[iy, ix]
    lab_out = np.full(lab.shape, -1, np.int16); lab_out[near == 1] = r6.SKIN; lab_out[near == 3] = r6.PURPLE
    lab_out[ndi.binary_dilation(B_case, iterations=3)] = -1          # the dial / case (steps A, B) stay as they are
    base = biharm_coarse(pr.H, ndi.binary_dilation(B | (ws == 3) | B_case, iterations=20) & ok | ~ok)
    if dbg:
        v = cv2.cvtColor(np.clip(crb * 30, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for k, colr in ((1, (150, 180, 230)), (2, (60, 60, 60)), (3, (130, 70, 130))):
            v[mk == k] = (0.5 * v[mk == k] + 0.5 * np.array(colr)).astype(np.uint8)
        hmap.contour(v, B, (0, 0, 255), 1); hmap.contour(v, ws == 3, (255, 0, 255), 1)
        cv2.imwrite(dbg.replace(".jpg", f"_strap{tilt}.jpg"), v)
    may = sel & ~d["protect"] & ~d["cap"] & np.isin(d["l"], [r6.BLACK, r6.SKIN, r6.PURPLE])
    # each face is edited only by the view that sees it best (a view smears what it sees at a grazing angle)
    N, _ = r6.normals(d["v"], d["f"])
    dots = np.stack([N @ rot_z(n, t) for t in STRAP_TILTS], 1)
    may &= np.argmax(dots, 1) == STRAP_TILTS.index(tilt)
    # projected outline (t0 = -inf: the walls are inside the outline seen along the case axis); faces up to 0.5 mm
    # behind the visible surface (the strap's own edge walls) follow it
    d, a = relief.paint_h(d, pr, B, base, r6.BLACK, lab_out, may, PPM, t0=-10.0, m_out=0.02, m_in=0.0, deep=0.5,
                          ring_mm=0.6, log=log)
    rep["C_faces_added"] = a
    # specks left round the watch (purple dots by the crown, gold crumbs on the lug ends): pieces < 0.15 mm2 take
    # their surround's colour
    V, F, L = d["v"], d["f"], d["l"]
    reg = r6.ball(V, F, c, 4.5, V[F].mean(1))
    L2 = r6.clean_specks(V, F, L, reg, None, 0.15, keep=d["protect"] | d["cap"], log=log)
    rep["C_speck_faces"] = int((L2 != L).sum()); d = dict(d); d["l"] = L2
    return d, rep


if __name__ == "__main__":
    ind, outd = Path(sys.argv[1]), Path(sys.argv[2]); outd.mkdir(parents=True, exist_ok=True)
    steps = sys.argv[3] if len(sys.argv) > 3 else "ABC"
    dg = r6.load(ind / "groom.npz")
    dg, rep = run(dg, steps, dbg=str(r6.H / "work" / "g7_outlines.jpg"))
    print("edges groom", r6.edge_stats(dg["f"]))
    r6.save(outd / "groom.npz", dg)
    import shutil; shutil.copy(ind / "bride.npz", outd / "bride.npz")
    json.dump(rep, open(outd / "g7.json", "w"), indent=1)
