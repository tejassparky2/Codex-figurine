"""Raised sculpted objects (buttons, brows, watch parts, jewellery) traced on a height map in their own frame and cut
into the mesh along the traced outline.

trace(): relief = height above a thin-plate base fitted to the surround (the object and its seed are masked out);
candidate = relief above a fraction of the object's peak, the piece that overlaps the seed; the outline then snaps
to the concave crease at the object's foot (watershed between a core marker and an outside marker).
paint(): the outline as a signed distance field -> conforming cut -> faces inside get lab_in, faces in the ring
around it that carry lab_in get lab_out."""
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import r6, hmap, cut


def frame_normal(V, F, sel):
    N, ar = r6.normals(V, F)
    n = (N[sel] * ar[sel, None]).sum(0)
    return n / np.linalg.norm(n)


def trace(H, seed, excl, ppm, dil=0.8, frac=0.25, tmin=0.05, core_er=0.15, ws_band=0.35, smooth=0.05,
          base_mask_extra=None, convex=False):
    """H height map (nan = background), seed bool, excl bool (pixels never inside, e.g. other objects).
    Returns B, rel, peak."""
    ok = np.isfinite(H)
    Mk = ndi.binary_dilation(seed, iterations=max(1, int(dil * ppm))) & ok
    bm = Mk if base_mask_extra is None else (Mk | base_mask_extra) & ok
    base = hmap.biharm(H, bm); rel = H - base
    peak = float(np.nanpercentile(rel[Mk], 97)) if Mk.any() else 0.3
    cand = (rel > max(tmin, frac * peak)) & Mk & ~excl
    lb, k = ndi.label(cand)
    if k == 0:
        return seed.copy(), rel, peak
    ov = ndi.sum(seed, lb, range(1, k + 1))
    B0 = lb == 1 + int(np.argmax(ov))
    cr = hmap.crease(H, ppm, 0.03); cr = cv2.GaussianBlur(np.clip(cr, 0, 20), (0, 0), 1.0)
    mk = np.zeros(H.shape, np.int32)
    mk[~ndi.binary_dilation(B0, iterations=max(1, int(ws_band * ppm))) | ~ok | excl] = 1
    inner = ndi.binary_erosion(B0, iterations=max(1, int(core_er * ppm)))
    if inner.sum() < 10:
        inner = B0 & (rel > 0.6 * peak)
    mk[inner] = 2
    B = watershed(cr, mk) == 2
    B = ndi.binary_opening(B, iterations=max(1, int(0.05 * ppm)))
    B = ndi.binary_fill_holes(B)
    lb, k = ndi.label(B)
    if k:
        B = lb == 1 + int(np.argmax(ndi.sum(B, lb, range(1, k + 1))))
    if convex:
        cn, _ = cv2.findContours(B.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        hull = cv2.convexHull(np.concatenate(cn))
        Bc = np.zeros(B.shape, np.uint8); cv2.fillPoly(Bc, [hull], 1); B = Bc.astype(bool)
    B = ndi.gaussian_filter(B.astype(np.float32), max(0.5, smooth * ppm)) > 0.5
    return B, rel, peak


def paint(d, pr, B, ring_mm, lab_in, lab_out, may_change, ppm, tol=0.5, log=print, keep_lab_out_inside=(),
          out_faces=None, deep=1.2):
    """cut along B's outline and relabel. may_change: faces allowed to change (bool, len F).  Faces inside -> lab_in;
    faces of lab_in in the ring (within ring_mm outside B) -> lab_out.  out_faces: extra faces (e.g. the old paint of
    this object) that also lose lab_in when they lie outside B.  Faces the map does not see (under an overhang, side
    walls) are labelled by their centroid's position in the map when they lie within `deep` mm behind the visible
    surface (so the back of the body is never touched)."""
    V, F, L = d["v"], d["f"], d["l"]
    ok = pr.ids >= 0
    zone_img = ndi.binary_dilation(B, iterations=max(1, int(ring_mm * ppm))) & ok
    zone_f = np.zeros(len(F), bool); zone_f[np.unique(pr.ids[zone_img])] = True
    if out_faces is not None:
        zone_f |= out_faces & may_change
    sdf = hmap.sdf_of(B, ppm, 1.0)
    allow = may_change & zone_f
    nf0 = len(F)
    V2, F2, arrs, inside, valid = pr.apply(V, F, sdf, [L, d["cap"], d["src"], d["protect"], zone_f, may_change], allow, tol=tol)
    L2, cap2, src2, prot2, zone2, may2 = arrs
    L2 = L2.copy()
    newin = inside & zone2 & may2
    if keep_lab_out_inside:
        newin &= ~np.isin(L2, keep_lab_out_inside)
    L2[newin] = lab_in
    L2[valid & ~inside & zone2 & may2 & (L2 == lab_in)] = lab_out
    # unseen faces of the zone (also faces that lie just outside the image window are left alone)
    rest = np.flatnonzero(zone2 & may2 & ~valid)
    if len(rest):
        C = V2[F2[rest]].mean(1)
        px, py, z = pr.pix(C)
        inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
        Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
        Dm = np.full(len(rest), 1e9); Dm[inb] = ndi.map_coordinates(Dmin, [py[inb], px[inb]], order=0)
        near = inb & (z <= Dm + deep)
        sv = np.full(len(rest), np.nan)
        sv[near] = ndi.map_coordinates(sdf, [py[near], px[near]], order=1, mode="nearest")
        fin = rest[near & (sv < 0)]; fout = rest[near & (sv >= 0)]
        if keep_lab_out_inside:
            fin = fin[~np.isin(L2[fin], keep_lab_out_inside)]
        L2[fin] = lab_in
        fout = fout[L2[fout] == lab_in]; L2[fout] = lab_out
    d = dict(d); d.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    return d, len(F2) - nf0


def debug(path, pr, B, rel, seed, peak, extra=None):
    a = hmap.vis(pr.H); b = hmap.vis(rel, -0.05, max(peak, 0.1) * 1.1)
    cr = hmap.crease(pr.H, pr.ppm, 0.03); e = hmap.vis(np.clip(cr, 0, 20), 0, 8)
    for im in (a, b, e):
        hmap.contour(im, seed, (255, 120, 0)); hmap.contour(im, B, (0, 0, 255))
        if extra is not None: hmap.contour(im, extra, (0, 200, 0))
    cv2.imwrite(path, np.concatenate([a, b, e], 1))


def fill_nan(img):
    m = ~np.isfinite(img)
    if not m.any(): return img
    _, (iy, ix) = ndi.distance_transform_edt(m, return_indices=True)
    return img[iy, ix]


def paint_h(d, pr, B, base, lab_in, lab_out, may_change, ppm, t0=0.08, m_out=0.15, m_in=0.2, ring_mm=0.6,
            deep=1.2, out_faces=None, keep=(), log=print, flip=False, ret=None):
    """Cut along a field that follows the SCULPT on steep walls: a vertex is inside when it lies in B (projected) and
    stands more than t0 mm above the base (the thin-plate surround), or lies deeper than m_in inside B.
        s = max(sdf - m_out, min(t0 - relief, sdf + m_in))
    The relief term is smooth in 3D along the object's side wall, so the foot ring runs at constant height instead
    of wandering up and down the wall (projected outlines do on steep walls).  Faces need not be visible in the map:
    every face of may_change whose centroid projects into dilate(B, ring) and lies within `deep` mm behind the
    visible surface is processed.  out_faces: the old paint of this object (loses lab_in outside).
    flip: for a recess (a dial): inside when the vertex lies LESS than t0 above the base (the recess floor).
    lab_out: a label, or an image (per pixel label, sampled at the face centroid; < 0 = leave).
    ret: a dict that receives 'inside' and 'left' (faces of lab_in that took lab_out) masks of the new mesh."""
    V, F, L = d["v"], d["f"], d["l"]
    sdf = hmap.sdf_of(B, ppm, 1.0)
    zone = ndi.binary_dilation(B, iterations=max(1, int(ring_mm * ppm)))
    base = fill_nan(base)
    Dmin = ndi.minimum_filter(np.where(np.isnan(pr.D), 1e9, pr.D), 5)
    fi = np.flatnonzero(may_change)
    C = V[F[fi]].mean(1); px, py, z = pr.pix(C)
    inb = (px > 1) & (py > 1) & (px < pr.W - 2) & (py < pr.W - 2)
    fi, px, py, z = fi[inb], px[inb], py[inb], z[inb]
    Dm = ndi.map_coordinates(Dmin, [py, px], order=0)
    zn = ndi.map_coordinates(zone.astype(np.float32), [py, px], order=0) > 0.5
    k = (z <= Dm + deep) & zn
    if out_faces is not None:
        k |= out_faces[fi] & (z <= Dm + deep)
    cand = np.zeros(len(F), bool); cand[fi[k]] = True
    vid = np.unique(F[cand])
    vx, vy, _ = pr.pix(V[vid])
    vx = np.clip(vx, 0, pr.W - 1); vy = np.clip(vy, 0, pr.W - 1)
    sd = ndi.map_coordinates(sdf, [vy, vx], order=1, mode="nearest")
    rel = (V[vid] - pr.c) @ pr.n - ndi.map_coordinates(base, [vy, vx], order=1, mode="nearest")
    s = np.full(len(V), np.nan)
    s[vid] = np.maximum(sd - m_out, np.minimum((rel - t0) if flip else (t0 - rel), sd + m_in))
    nf0 = len(F)
    V2, F2, arrs, n = cut.split(V, F, s, [L, d["cap"], d["src"], d["protect"], cand, may_change])
    L2, cap2, src2, prot2, cand2, may2 = arrs
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = s; s2[len(V):] = 0.0
    sv = s2[F2]; valid = np.isfinite(sv).all(1) & cand2 & may2
    inside = valid & (np.nanmean(np.where(np.isfinite(sv), sv, 0), 1) < 0)
    L2 = L2.copy()
    newin = inside & ~np.isin(L2, keep) if keep else inside
    L2[newin] = lab_in
    lo = valid & ~inside & (L2 == lab_in)
    if np.ndim(lab_out) == 0:
        L2[lo] = lab_out
    else:
        j = np.flatnonzero(lo); qx, qy, _ = pr.pix(V2[F2[j]].mean(1))
        qx = np.clip(np.round(qx).astype(int), 0, pr.W - 1); qy = np.clip(np.round(qy).astype(int), 0, pr.W - 1)
        lv = np.asarray(lab_out)[qy, qx]; L2[j[lv >= 0]] = lv[lv >= 0]
    if ret is not None:
        ret["inside"] = inside; ret["left"] = lo & (L2 != lab_in)
    d = dict(d); d.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    return d, len(F2) - nf0
