"""Small parts: a bead necklace (+ pendant) on the neck, traced on the sculpt (port of r6 s_b56 without its r5u seed).
  relief = height above a grey opening of the height map (a disc of OPEN_MM rolls over the beads, not over the neck);
  candidate = relief > T_REL on skin (or on small gold pieces = jewellery paint; the gown's gold reaches the crop rim
  and is excluded), away from depth jumps (chin over the neck, gown edge), closed;
  the necklace = candidate pieces touching the jewellery gold OR the piece under / nearest the anchor (the anchor is a
  rough point on the necklace, e.g. the pendant); outline snapped to the band's concave foot (watershed), blurred;
  cut in from several views (best-view ownership), specks < 0.15 mm2 cleaned.
run(d, feat, log) -> d, info"""
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import r6, hmap, relief


def view_dir(yaw):
    t = np.radians(yaw); return np.array([np.sin(t), -np.cos(t), 0.0])


def jewel_gold(d, c, r):
    """gold pieces fully inside the ball (r mm): jewellery paint; a gold piece reaching the rim is the gown."""
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1)
    sel = r6.ball(V, F, c, r, cen) & (L == r6.GOLD)
    out = np.zeros(len(F), bool)
    idx = np.flatnonzero(sel)
    if not len(idx):
        return out
    comp, n = r6.components(F, sel)
    allb = r6.ball(V, F, c, r, cen)
    # rim faces of the ball: faces in the ball with a neighbour outside
    fa, fb = r6.adjacency(F)
    rimf = np.unique(np.r_[fa[allb[fa] & ~allb[fb]], fb[allb[fb] & ~allb[fa]]])
    open_c = np.unique(comp[rimf[comp[rimf] >= 0]])
    keep = np.setdiff1d(np.unique(comp[idx]), open_c)
    out[idx[np.isin(comp[idx], keep)]] = True
    return out


def trace(d, c, yaw, jg, half, ppm, T_REL, OPEN_MM, SMOOTH, anchor=None, dbg=None):
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1)
    sel = r6.ball(V, F, c, 1.5 * half, cen)
    n = view_dir(yaw)
    pr = hmap.Proj(V, F, c, n, [0, 0, 1], half, ppm, sel)
    ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
    H = np.where(ok, pr.H, np.nanmin(pr.H[ok]) - 2).astype(np.float32)
    k = int(OPEN_MM * ppm); se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))
    rel = np.where(ok, H - cv2.morphologyEx(H, cv2.MORPH_OPEN, se), 0)
    jump = (ndi.maximum_filter(H, 7) - ndi.minimum_filter(H, 7)) > 0.6
    gold = ok & jg[np.maximum(pr.ids, 0)]
    neckish = ok & ((lab == r6.SKIN) | gold)
    cand = (rel > T_REL) & neckish & ~ndi.binary_dilation(jump, iterations=2)
    cand = ndi.binary_closing(cand, iterations=int(0.12 * ppm)) & neckish
    lb, nl = ndi.label(cand)
    keep = set(np.unique(lb[gold & cand & (lb > 0)]).tolist())
    if anchor is not None and nl:
        ax, ay, _ = pr.pix(np.asarray(anchor, float)[None])
        ax, ay = float(ax[0]), float(ay[0])
        if 0 <= ax < pr.W and 0 <= ay < pr.W:
            # the piece under the anchor, else the biggest piece within 0.6 mm of it
            dist = ndi.distance_transform_edt(lb == 0)
            win = np.zeros(lb.shape, bool); cv2.circle(win.view(np.uint8), (int(ax), int(ay)), int(0.6 * ppm), 1, -1)
            ids_, cnt = np.unique(lb[win & (lb > 0)], return_counts=True)
            if len(ids_):
                sizes = ndi.sum(np.ones_like(lb), lb, ids_)
                keep.add(int(ids_[np.argmax(sizes)]))
    keep = sorted(keep)
    B0 = np.isin(lb, keep) & (lb > 0)
    B0 = ndi.binary_fill_holes(B0)
    crb = cv2.GaussianBlur(np.clip(np.nan_to_num(hmap.crease(pr.H, ppm, 0.03)), 0, 30).astype(np.float32), (0, 0), 1.0)
    mk = np.zeros(lab.shape, np.int32)
    mk[~ndi.binary_dilation(B0, iterations=int(0.25 * ppm)) | ~neckish] = 1
    mk[ndi.binary_erosion(B0, iterations=int(0.12 * ppm))] = 2
    B = watershed(crb, mk) == 2
    B = ndi.binary_fill_holes(B)
    B = ndi.gaussian_filter(B.astype(np.float32), SMOOTH * ppm) > 0.5
    if dbg:
        a = hmap.vis(np.clip(rel, 0, 0.5), 0, 0.5); e = cv2.cvtColor(np.clip(crb * 30, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for im in (a, e):
            hmap.contour(im, gold, (0, 200, 255)); hmap.contour(im, B, (0, 0, 255))
        cv2.imwrite(dbg, np.concatenate([a, e], 1))
    return pr, B & neckish, sel, n, len(keep)


def run(d, feat, log=print):
    c = np.asarray(feat.get("centre", feat["at"]), float)
    half, ppm = feat.get("half", 6.0), feat.get("ppm", 60)
    views = tuple(feat.get("views", (0, 45)))
    T_REL, OPEN_MM, SMOOTH = feat.get("t_rel", 0.07), feat.get("open_mm", 1.0), feat.get("smooth", 0.12)
    rep = {}
    for yaw in views:
        jg = jewel_gold(d, c, feat.get("gold_r", 8.0))
        dbg = feat["dbg"].replace(".jpg", f"_{yaw}.jpg") if feat.get("dbg") else None
        pr, B, sel, n, nk = trace(d, c, yaw, jg, half, ppm, T_REL, OPEN_MM, SMOOTH, anchor=feat.get("at"), dbg=dbg)
        V, F, L = d["v"], d["f"], d["l"]
        N, _ = r6.normals(V, F)
        dots = np.stack([N @ view_dir(t) for t in views], 1)
        own = np.argmax(dots, 1) == views.index(yaw)
        may = sel & own & ((L == r6.SKIN) | jg) & ~d["protect"] & ~d["cap"]
        d, a = relief.paint_h(d, pr, B, pr.H, r6.GOLD, r6.SKIN, may, ppm, t0=-10.0, m_out=0.02, m_in=0.0, deep=0.4,
                              ring_mm=0.5, log=log)
        rep[f"view{yaw}_mm2"] = round(float(B.sum()) / ppm ** 2, 2); rep[f"view{yaw}_pieces"] = nk
        rep[f"view{yaw}_faces_added"] = a
    if feat.get("graze_smooth"):
        # where every view saw the band at a grazing angle (its ends going round the neck) the traced outline is
        # ragged: there the edge is redrawn ON THE MESH (smooth3d: indicator diffused, zero-level cut)
        import smooth3d
        from scipy.spatial import cKDTree
        import scipy.sparse as sps
        V, F = d["v"], d["f"]; N, Ar = r6.normals(V, F); C = V[F].mean(1)
        zone = r6.ball(V, F, c, feat.get("speck_r", 7.0), C)
        zi = np.flatnonzero(zone)
        # coarse surface normal (area-weighted over graze_mm): a bead's own bumps do not count, the band's turn does
        tr = cKDTree(C[zi]); pairs = tr.query_pairs(feat.get("graze_mm", 1.0), output_type="ndarray")
        M = sps.coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(zi), len(zi))).tocsr()
        M = M + M.T + sps.identity(len(zi))
        Nc = M @ (N[zi] * Ar[zi, None]); Nc /= np.maximum(np.linalg.norm(Nc, axis=1, keepdims=True), 1e-12)
        best = np.max(np.stack([Nc @ view_dir(t) for t in views], 1), 1)
        gz = np.zeros(len(F), bool); gz[zi[best < np.cos(np.radians(feat.get("graze_deg", 50)))]] = True
        for _ in range(feat.get("graze_grow", 6)):          # grow by vertex-sharing rings
            vm = np.zeros(len(V), bool); vm[F[gz].ravel()] = True; gz = gz | vm[F].any(1)
        d, sinf = smooth3d.smooth(d, gz, r6.GOLD, r6.SKIN, iters=feat["graze_smooth"], log=log)
        rep["graze_smooth"] = sinf
    V, F, L = d["v"], d["f"], d["l"]
    reg = r6.ball(V, F, c, feat.get("speck_r", 7.0), V[F].mean(1))
    L2 = r6.clean_specks(V, F, L, reg, [r6.SKIN, r6.GOLD], feat.get("speck_mm2", 0.15), keep=d["protect"] | d["cap"], log=log)
    rep["speck_faces"] = int((L2 != L).sum()); d = dict(d); d["l"] = L2
    log(f"    necklace {feat['id']}: {rep}")
    return d, rep
