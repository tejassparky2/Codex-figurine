"""Round 7: smooth the outer outline of a designed eye (lash + white + iris) near one point, e.g. a blunt lash end.
In a projection along the local surface normal, U = the eye labels (black, white); its outline is blurred (Gaussian,
sigma mm) and blended back to the old outline over a window (smoothstep, r_win mm): the step at a blunt lash end
becomes a taper, the concave corner fills with lash black, the convex one rounds off.  Conforming cut along the
blended outline; skin inside -> black (lash), black / white outside -> skin.  Changed faces are marked protected
(they are designed now).  Iris / white / lash boundaries inside the eye are not touched.
taper(d, C, r_win=0.9, sigma=0.3) -> d, info"""
import numpy as np
from scipy import ndimage as ndi
import r6, hmap, relief, cut


def taper(d, C, r_win=0.9, sigma=0.3, ppm=200, half=None, labels=(1, 2), lab_in=1, log=print, name="taper", dbg=None):
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1); C = np.asarray(C, float)
    half = half or (r_win + 0.6)
    near = r6.ball(V, F, C, 0.6, cen)
    nrm = relief.frame_normal(V, F, near)
    sel = r6.ball(V, F, C, 2 * half + 0.5, cen)
    pr = hmap.Proj(V, F, C, nrm, [0, 0, 1], half, ppm, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0); lab = np.where(ok, L[fid], -1)
    U = ok & np.isin(lab, labels)
    Us = ndi.gaussian_filter(U.astype(np.float32), sigma * ppm) > 0.5
    sdU = hmap.sdf_of(U, ppm, 1.0); sdS = hmap.sdf_of(Us, ppm, 1.0)
    yy, xx = np.mgrid[0:pr.W, 0:pr.W]
    cx, cy, _ = pr.pix(C[None]); r = np.hypot(xx - cx[0], yy - cy[0]) / ppm
    w = np.clip(1 - r / r_win, 0, 1); w = w * w * (3 - 2 * w)
    sdf = (w * sdS + (1 - w) * sdU).astype(np.float32)
    allow = r6.ball(V, F, C, r_win + 0.1, cen) & ~d["cap"] & np.isin(L, [0] + list(labels))
    V2, F2, arr2, inside, valid = pr.apply(V, F, sdf, [L, d["cap"], d["src"], d["protect"]], allow)
    L2, cap2, src2, prot2 = arr2
    old = L2.copy(); L2 = L2.copy(); prot2 = prot2.copy()
    L2[valid & inside & (old == 0)] = lab_in
    L2[valid & ~inside & np.isin(old, labels)] = 0
    ch = L2 != old; prot2[ch] = True
    _, ar = r6.normals(V2, F2)
    info = dict(to_lash_mm2=round(float(ar[ch & (L2 == lab_in)].sum()), 4), to_skin_mm2=round(float(ar[ch & (L2 == 0)].sum()), 4),
                faces_added=len(F2) - len(F))
    log(f"    {name}: {info}")
    if dbg:
        import cv2
        g = hmap.vis(pr.H); hmap.contour(g, U, (255, 128, 0)); hmap.contour(g, Us, (0, 255, 0))
        hmap.contour(g, sdf < 0, (0, 0, 255)); cv2.circle(g, (int(cx[0]), int(cy[0])), int(r_win * ppm), (0, 200, 255), 1)
        cv2.imwrite(dbg, g)
    d2 = dict(d); d2.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    return d2, info
