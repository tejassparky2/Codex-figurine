"""Small parts: a raised earring medallion (+ the drop hanging from it) traced on the sculpt; the gold smear the fast
pass left round it (a flat lobe / cheek) goes back to the colour next to it.
  1. frame: area normal round the anchor (the medallion's centre, one rough point), height map along it.
  2. cores: relief above a grey opening (a disc of open_mm rolls over the medallion, not over the lobe) above
     core_mm; the cores kept are the one under the anchor and every core that is mostly gold already (the drop).
     A flat gold smear has no relief and is never a core.
  3. outline: watershed on the concavity image between the eroded cores and the flat surround: the boundary snaps
     to the medallion's foot crease; light blur.
  4. paint (relief.paint_h, projected outline): gold inside; gold outside it within ring_mm takes the nearest
     non-gold label of the map (skin on the lobe, black at the hair); specks < speck_mm2 within speck_r.
  5. sandwich (optional): a piece that left gold but is bordered by gold on > `sandwich` of its edges is the jewellery's
     own rope where the outline has a notch (no crease between medallion and drop): it goes back to gold.
     Tried first and dropped: keep gold on relief > 0.05/0.1 mm (sliver unchanged, the earring-top fixture failed);
     closing the outline 0.25/0.4 mm (sliver 0.152 -> 0.135/0.114 mm2 only).
run(d, feat, log) -> d, info"""
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import r6, hmap, relief


def view_dir(yaw):
    t = np.radians(yaw); return np.array([np.sin(t), -np.cos(t), 0.0])


def trace(d, c, n, feat, dbg=None):
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1)
    half, ppm = feat.get("half", 2.5), feat.get("ppm", 80)
    sel = r6.ball(V, F, c, 1.6 * half, cen)
    pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, ppm, sel)
    ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
    H = np.where(ok, pr.H, np.nanmin(pr.H[ok]) - 2).astype(np.float32)
    k = int(feat.get("open_mm", 0.7) * ppm); se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))
    rel = np.where(ok, H - cv2.morphologyEx(H, cv2.MORPH_OPEN, se), 0)
    jump = (ndi.maximum_filter(H, 5) - ndi.minimum_filter(H, 5)) > 0.5
    core = (rel > feat.get("core_mm", 0.2)) & ok & ~ndi.binary_dilation(jump, iterations=3)
    lb, nl = ndi.label(core)
    cx, cy, _ = pr.pix(c[None]); cx, cy = int(round(cx[0])), int(round(cy[0]))
    keep = set(); anchor_cores = []
    if nl:
        gold = ndi.mean((lab == r6.GOLD).astype(float), lb, np.arange(1, nl + 1))
        win = np.zeros(lb.shape, np.uint8); cv2.circle(win, (cx, cy), int(0.3 * ppm), 1, -1)
        keep = set(np.unique(lb[(win > 0) & (lb > 0)]).tolist())
        anchor_cores = sorted(keep)
        # chain: mostly-gold cores touching the kept ones (within chain_mm) belong to the same earring (the drop);
        # a raised lobe carrying the smear sits apart and is not taken
        gap = int(round(feat.get("chain_mm", 0.12) * ppm))
        while keep:
            K = ndi.binary_dilation(np.isin(lb, sorted(keep)), iterations=max(1, gap))
            new = set(np.unique(lb[K & (lb > 0)]).tolist()) - keep
            new = {i for i in new if gold[i - 1] > 0.6}
            if not new:
                break
            keep |= new
    C = np.isin(lb, sorted(keep)) & (lb > 0)
    crb = cv2.GaussianBlur(np.clip(np.nan_to_num(hmap.crease(pr.H, ppm, 0.03)), 0, 30).astype(np.float32), (0, 0), 1.0)
    mk = np.zeros(lab.shape, np.int32)
    flat = (rel < feat.get("flat_mm", 0.04)) | ~ok
    mk[flat & ~ndi.binary_dilation(C, iterations=int(0.15 * ppm))] = 1
    mk[ndi.binary_erosion(C, iterations=int(0.05 * ppm))] = 2
    B = watershed(crb, mk) == 2
    B = ndi.binary_fill_holes(B)
    # the medallion is convex: its outline is the convex hull of the anchor's core grown to the foot crease (the
    # side where it hangs from the lobe has no crease to snap to and would leave a notch)
    if anchor_cores:
        A0 = np.isin(lb, anchor_cores)
        lbB, _ = ndi.label(B)
        ids_ = np.unique(lbB[A0 & (lbB > 0)])
        med = np.isin(lbB, ids_[ids_ > 0]) & ndi.binary_dilation(A0, iterations=int(feat.get("grow_mm", 0.25) * ppm))
        pts = np.argwhere(med)[:, ::-1].astype(np.int32)
        if len(pts) >= 3:
            hull = np.zeros(B.shape, np.uint8); cv2.fillPoly(hull, [cv2.convexHull(pts)], 1)
            B |= (hull > 0) & ok
    B = ndi.gaussian_filter(B.astype(np.float32), feat.get("smooth", 0.04) * ppm) > 0.5
    # nearest non-gold label (per pixel) for the gold that leaves
    ng = ok & (lab != r6.GOLD) & (lab >= 0)
    if ng.any():
        _, (iy, ix) = ndi.distance_transform_edt(~ng, return_indices=True)
        near = lab[iy, ix]
    else:
        near = np.full(lab.shape, r6.SKIN)
    near = np.where(ok, near, -1)
    rep = dict(normal=n.round(3).tolist(), cores=len(keep), outline_mm2=round(float(B.sum()) / ppm ** 2, 3),
               gold_before_mm2=round(float(((lab == r6.GOLD) & ok).sum()) / ppm ** 2, 3))
    if dbg:
        a = hmap.vis(np.clip(rel, 0, 0.4), 0, 0.4); e = cv2.cvtColor(np.clip(crb * 20, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for im in (a, e):
            hmap.contour(im, lab == r6.GOLD, (0, 200, 255)); hmap.contour(im, C, (0, 255, 0)); hmap.contour(im, B, (0, 0, 255))
        cv2.imwrite(dbg, np.concatenate([a, e], 1))
    return pr, B, near, sel, rep


def sandwich(d, left, c, frac, R):
    """gold that left the outline but lies between gold on (almost) all sides is a sliver of the jewellery itself (the
    outline has a notch where the drop's rope meets the medallion): such pieces go back to gold.  Per edge-connected
    piece of `left`: share of its border edges whose other face is gold; > frac -> gold again.  In place."""
    V, F, L = d["v"], d["f"], d["l"]
    reg = np.flatnonzero(r6.ball(V, F, c, R, V[F].mean(1)))
    lf = left[reg]
    if not lf.any():
        return 0
    comp, nc = r6.components(F[reg], lf)
    fa, fb = r6.adjacency(F[reg])
    xa, xb = lf[fa], lf[fb]
    m = xa != xb                                   # border edges of the left pieces
    inner = np.where(xa[m], fa[m], fb[m]); outer = np.where(xa[m], fb[m], fa[m])
    g = (L[reg[outer]] == r6.GOLD).astype(float)
    tot = np.bincount(comp[inner], minlength=nc).astype(float); gs = np.bincount(comp[inner], g, minlength=nc)
    back = np.flatnonzero(gs > frac * np.maximum(tot, 1))
    sel = np.isin(comp, back) & lf
    L[reg[sel]] = r6.GOLD
    return int(sel.sum())


def run(d, feat, log=print):
    V, F = d["v"], d["f"]; cen = V[F].mean(1)
    c = np.asarray(feat["at"], float)
    ppm = feat.get("ppm", 80)
    nf = relief.frame_normal(V, F, r6.ball(V, F, c, feat.get("normal_r", 1.0), cen))
    views = [nf if v == "frame" else view_dir(v) for v in feat.get("views", ["frame"])]
    rep = {}
    for iv, n in enumerate(views):
        dbg = feat["dbg"].replace(".jpg", f"_{iv}.jpg") if feat.get("dbg") else None
        pr, B, near, sel, r = trace(d, c, n, feat, dbg)
        V, F, L = d["v"], d["f"], d["l"]
        N, _ = r6.normals(V, F)
        own = np.argmax(np.stack([N @ w for w in views], 1), 1) == iv
        # a face seen at a grazing angle in this view is not decided here (its projection is unreliable)
        may = sel & own & (N @ n > feat.get("min_cos", 0.35)) & np.isin(L, [r6.GOLD, r6.SKIN]) & ~d["protect"] & ~d["cap"]
        rt = {}
        d, a = relief.paint_h(d, pr, B, pr.H, r6.GOLD, near, may, ppm, t0=-10.0, m_out=0.02, m_in=0.0, deep=0.4,
                              ring_mm=feat.get("ring_mm", 2.0), log=log, ret=rt)
        r["faces_added"] = a
        if feat.get("sandwich"):
            r["sandwich_reverted"] = sandwich(d, rt["left"], c, feat["sandwich"], feat.get("speck_r", 2.5) + 1.0)
        rep[f"view{iv}"] = r
    V, F, L = d["v"], d["f"], d["l"]
    reg = r6.ball(V, F, c, feat.get("speck_r", 2.5), V[F].mean(1))
    L2 = r6.clean_specks(V, F, L, reg, None, feat.get("speck_mm2", 0.1), keep=d["protect"] | d["cap"], log=log)
    rep["speck_faces"] = int((L2 != L).sum()); d = dict(d); d["l"] = L2
    log(f"    earring {feat['id']}: {rep}")
    return d, rep
