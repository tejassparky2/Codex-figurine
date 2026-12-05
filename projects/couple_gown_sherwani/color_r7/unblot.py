"""Round 7: relabel a paint blot that sits inside one crease-bounded region of the sculpt (no sculpted feature under it).
In a projection along n, the height map's crease lines (concavity > thr) split the surface into regions; the region
that contains the skin seed point is the 'host'.  Pixels of the host region inside a window (r_win mm round the blot
centre) that carry label `frm` become `to`; the cut follows the blended outline (the host's crease edge inside the
window, the old paint edge outside it), conforming (cut.split), protected / cap faces never change.
unblot(d, C, n, seed, blot, frm, to, ...) -> d, info"""
import numpy as np
from scipy import ndimage as ndi
import cv2
import r6, hmap


def unblot(d, C, n, seed, blot, frm, to, half=1.8, ppm=140, ball_r=2.6, thr=3.0, r_win=1.2, close_px=2, log=print,
           name="unblot", dbg=None, keep_out=None):
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1)
    C = np.asarray(C, float); n = np.asarray(n, float); n /= np.linalg.norm(n)
    sel = r6.ball(V, F, C, ball_r, cen)
    pr = hmap.Proj(V, F, C, n, [0, 0, 1], half, ppm, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0); lab = np.where(ok, L[fid], -1)
    prot = ok & (d["protect"][fid] | d["cap"][fid])
    cr = hmap.crease(pr.H, ppm, 0.03); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 20).astype(np.float32), (0, 0), 1.0)
    wall = cr > thr
    if close_px:
        wall = ndi.binary_closing(wall, iterations=close_px)
    lb, k = ndi.label(~wall & ok)
    sx, sy, _ = pr.pix(np.asarray(seed, float)[None]); sx, sy = int(round(sx[0])), int(round(sy[0]))
    host = int(lb[sy, sx])
    if host == 0:
        log(f"    {name}: seed on a crease: skipped"); return d, dict(skipped=True)
    bx, by, _ = pr.pix(np.asarray(blot, float)[None])
    yy, xx = np.mgrid[0:pr.W, 0:pr.W]
    win = np.hypot(xx - bx[0], yy - by[0]) / ppm < r_win
    # host region, grown half a crease width so the new edge sits on the crease line, not beside it
    hostm = ndi.binary_dilation(lb == host, iterations=max(1, int(0.03 * ppm))) & ok
    tgt = hostm & win & (lab == frm) & ~prot
    if keep_out is not None:
        tgt &= ~keep_out(pr, lab)
    # new label image of the window: `to` where tgt, else old
    newto = (lab == to) | tgt
    # blended field: inside the window the new outline, outside the old one
    sd_new = hmap.sdf_of(newto, ppm, 1.0); sd_old = hmap.sdf_of(lab == to, ppm, 1.0)
    rr = np.hypot(xx - bx[0], yy - by[0]) / ppm
    w = np.clip((r_win + 0.15 - rr) / 0.3, 0, 1)
    sdf = (w * sd_new + (1 - w) * sd_old).astype(np.float32)
    allow = sel & np.isin(L, [frm, to]) & ~d["protect"] & ~d["cap"] & (np.linalg.norm(cen - np.asarray(blot, float), axis=1) < r_win + 0.6)
    V2, F2, arr2, inside, valid = pr.apply(V, F, sdf, [L, d["cap"], d["src"], d["protect"]], allow)
    L2, cap2, src2, prot2 = arr2
    old = L2.copy(); L2 = L2.copy()
    L2[valid & inside & (old == frm)] = to
    _, ar = r6.normals(V2, F2)
    info = dict(host_px=int((lb == host).sum()), target_mm2=round(float(tgt.sum()) / ppm**2, 4),
                changed_mm2=round(float(ar[L2 != old].sum()), 4), faces_added=len(F2) - len(F))
    log(f"    {name}: {info}")
    if dbg:
        g = hmap.vis(pr.H)
        rnd = np.random.RandomState(1).randint(40, 255, (k + 1, 3)).astype(np.uint8); rnd[0] = 0
        reg = rnd[lb]; reg[lb == host] = (0, 200, 0)
        ov = g.copy(); hmap.contour(ov, lab == frm, (0, 0, 255)); hmap.contour(ov, tgt, (255, 0, 255))
        cv2.circle(ov, (int(bx[0]), int(by[0])), int(r_win * ppm), (0, 200, 255), 1); cv2.circle(ov, (sx, sy), 4, (0, 255, 0), -1)
        cv2.imwrite(dbg, np.concatenate([ov, reg, hmap.vis(cr, 0, 10)], 1))
    d2 = dict(d); d2.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    return d2, info
