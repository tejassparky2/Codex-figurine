"""Snap a colour boundary to the sculpt in one view: label watershed on the concavity image.
Markers = the current regions of colour A and of the other colours, eroded er_mm (so the boundary may move by up to
about er_mm; a pair (er_A, er_others) lets A give up a wider band than the others take), anything else (other colours, protected faces, background) fixed.  The watershed line then runs along
the strongest concave crease near the old boundary; A's mask is smoothed (curvature flow) and cut into the mesh.
Several views: give `views` (list of camera directions) and `vi` (this view's index); a face is edited only by the
view that sees it most squarely.
snap(d, c, n, half, ppm, lab_a, others, ...) -> d, info"""
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import r6, hmap, relief


def crease_img(pr, scale=0.03, blur=1.0):
    cr = hmap.crease(pr.H, pr.ppm, scale)
    return cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 30).astype(np.float32), (0, 0), blur)


def snap(d, c, n, half, ppm, lab_a, others, er_mm=0.2, smooth_mm=0.08, deep=0.4, sel_r=None, may_extra=None,
         views=None, vi=0, up=(0, 0, 1), dbg=None, log=print, fixed_faces=None, m_out=0.02, vote=None, vote_thr=1.0,
         seeds=None):
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1)
    sel = r6.ball(V, F, c, sel_r or 1.6 * half, cen)
    pr = hmap.Proj(V, F, c, n, list(up), half, ppm, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
    lab = np.where(ok, L[fid], -1)
    fixed = ~ok | ~np.isin(lab, [lab_a] + list(others)) | (d["protect"][fid] & ok) | (d["cap"][fid] & ok)
    if fixed_faces is not None:
        fixed |= ok & fixed_faces[fid]
    er_a, er_o = (er_mm, er_mm) if np.ndim(er_mm) == 0 else er_mm      # a pair: (colour A, the others)
    mk = np.zeros(lab.shape, np.int32)
    mk[ndi.binary_erosion((lab == lab_a) & ~fixed, iterations=max(1, int(er_a * ppm)))] = 1
    for k, cl in enumerate(others):
        mk[ndi.binary_erosion((lab == cl) & ~fixed, iterations=max(1, int(er_o * ppm)))] = 2 + k
    crb = crease_img(pr)
    if vote is not None:
        # region vote: the sculpt's creases (crease > vote_thr) cut the map into regions (forehead, hair strips between
        # the grooves, a brow pad's strips); a region whose paint is >= vote of one colour becomes a marker of that colour
        # whole (paint that crossed a crease -- a wedge of hair paint on the forehead -- goes back to its region's colour)
        R = crb > vote_thr
        rg, nr = ndi.label(~R & ~fixed)
        ids_ = [lab_a] + list(others)
        cnt = np.stack([ndi.sum(lab == cl, rg, range(1, nr + 1)) for cl in ids_], 1)
        tot = np.maximum(cnt.sum(1), 1); best = np.argmax(cnt, 1); share = cnt.max(1) / tot
        dec = np.zeros(nr + 1, np.int32); ok_r = (share >= vote) & (tot > 20)
        dec[1:][ok_r] = np.where(best[ok_r] == 0, 1, best[ok_r] + 1)
        mv = dec[rg]; mk = np.where(mv > 0, mv, mk)
    if seeds:
        # region seeds: [(3D point, colour)]: the crease region holding the point's pixel becomes a marker of that colour
        # whole (the sculpt's part decides, not the old paint: G4 the collar roll purple, the neck recess under the beard
        # black)
        R = crb > vote_thr
        rg, nr = ndi.label(~R & ~fixed)
        ids_ = [lab_a] + list(others)
        for p, cl in seeds:
            px, py, _ = pr.pix(np.asarray(p, float)[None])
            k = rg[int(round(py[0])), int(round(px[0]))] if 0 <= px[0] < pr.W and 0 <= py[0] < pr.W else 0
            if k > 0:
                mk[rg == k] = 1 if cl == lab_a else 2 + list(others).index(cl)
            else:
                log(f"    seed {p} not on a region in this view")
    mk[fixed] = 99
    ws = watershed(crb, mk)
    A0 = ws == 1
    A = (ndi.gaussian_filter(A0.astype(np.float32), max(0.5, smooth_mm * ppm)) > 0.5) & (ws != 99)
    oth = (ws >= 2) & (ws < 99)
    _, (iy, ix) = ndi.distance_transform_edt(~oth, return_indices=True)
    near = ws[iy, ix]
    lab_out = np.full(lab.shape, -1, np.int16)
    for k, cl in enumerate(others):
        lab_out[near == 2 + k] = cl
    lab_out[ws == 99] = -1
    may = sel & np.isin(L, [lab_a] + list(others)) & ~d["protect"] & ~d["cap"]
    if fixed_faces is not None:
        may &= ~fixed_faces
    if may_extra is not None:
        may &= may_extra
    if views is not None:
        N, _ = r6.normals(V, F)
        dots = np.stack([N @ np.asarray(v, float) for v in views], 1)
        may &= np.argmax(dots, 1) == vi
    if dbg:
        v = cv2.cvtColor(np.clip(crb * 30, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        hmap.contour(v, lab == lab_a, (0, 200, 255), 1); hmap.contour(v, A, (0, 0, 255), 1)
        cv2.imwrite(dbg, v)
    # out_faces: colour-A faces anywhere in the view may go back (not only near the new line): a tooth of old paint
    # that the new line leaves > ring_mm away (G2: 0.57 mm) would otherwise stay as an island
    d, a = relief.paint_h(d, pr, A, pr.H, lab_a, lab_out, may, ppm, t0=-10.0, m_out=m_out, m_in=0.0, deep=deep,
                          ring_mm=max(0.3, max(er_a, er_o) + 0.1), out_faces=may & (L == lab_a), log=log)
    info = dict(changed_mm2=round(float((A != (lab == lab_a)).sum()) / ppm ** 2, 3), faces_added=a)
    return d, info


def view_dir(yaw, elev=0.0):
    t, e = np.radians(yaw), np.radians(elev)
    return np.array([np.sin(t) * np.cos(e), -np.cos(t) * np.cos(e), np.sin(e)])
