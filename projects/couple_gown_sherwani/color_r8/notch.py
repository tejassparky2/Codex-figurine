"""One short designed curve across a notch in a two-colour line (coordinator, G4): in one view the line is a graph
y(x) (colour A above, B below); between x_a and x_b it is replaced by a cubic Hermite curve through the line on either
side (positions and slopes fitted over FIT_MM beyond each end), and the mesh is cut along it (relief.paint_h, a pure
projected cut) on the faces seen in that window only.  Everything outside [x_a, x_b] is left as it was.
notch(d, c, n, half, ppm, lab_a, lab_b, xa, xb, dbg) -> d, info      (xa, xb in mm from the view centre, screen right +)"""
import numpy as np, cv2
from scipy import ndimage as ndi
import r6, hmap, relief

FIT_MM = 0.35


def line_y(lab, a, b):
    """per column: the first row (from the top) where colour a is directly above colour b (nan where none)."""
    W = lab.shape[1]; y = np.full(W, np.nan)
    t = (lab[:-1] == a) & (lab[1:] == b)
    for x in range(W):
        r = np.flatnonzero(t[:, x])
        if len(r): y[x] = r[0] + 0.5
    return y


def notch(d, c, n, half, ppm, lab_a, lab_b, xa, xb, dbg=None, up=(0, 0, 1), log=print):
    V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1)
    sel = r6.ball(V, F, c, 1.6 * half, cen)
    pr = hmap.Proj(V, F, c, n, list(up), half, ppm, sel)
    ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0); lab = np.where(ok, L[fid], -1)
    fixed = ~ok | ~np.isin(lab, [lab_a, lab_b]) | (d["protect"][fid] & ok) | (d["cap"][fid] & ok)
    y = line_y(lab, lab_a, lab_b)
    W = pr.W; X = np.arange(W) + 0.5
    ia, ib = int(W / 2 + xa * ppm), int(W / 2 + xb * ppm); k = int(FIT_MM * ppm)
    def fit(lo, hi):
        xs = np.arange(lo, hi); ys = y[lo:hi]; m = np.isfinite(ys)
        p = np.polyfit(X[xs[m]], ys[m], 1); return p
    pa = fit(ia - k, ia); pb = fit(ib, ib + k)
    x0, x1 = X[ia], X[ib]; y0, y1 = np.polyval(pa, x0), np.polyval(pb, x1); s0, s1 = pa[0], pb[0]
    t = (X[ia:ib] - x0) / (x1 - x0); h = x1 - x0
    h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t; h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
    ynew = h00 * y0 + h10 * h * s0 + h01 * y1 + h11 * h * s1
    A = lab == lab_a
    rows = np.arange(W)[:, None] + 0.5
    Y = np.full(W, -1e9); Y[ia:ib] = ynew
    band = np.zeros_like(A); band[:, ia:ib] = True
    # only pixels within 1.2 mm of the old line or the new curve, in the window columns, change
    yo = np.nan_to_num(y, nan=-1e9)[None, :]
    near = band & ((np.abs(rows - yo) < 1.2 * ppm) | (np.abs(rows - Y[None, :]) < 1.2 * ppm))
    A_new = np.where(near & ~fixed, rows < Y[None, :], A)
    lab_out = np.where(np.isin(lab, [lab_a, lab_b]) & ~fixed, lab_b, -1).astype(np.int16)
    # faces that may change: seen in the window band, colour a or b, not protected
    may = sel & np.isin(L, [lab_a, lab_b]) & ~d["protect"] & ~d["cap"]
    px, py, z = pr.pix(cen); inw = (px >= ia - 2) & (px <= ib + 2) & (py > 0) & (py < W)
    may &= inw
    chg = (A_new != A) & ok
    if dbg:
        im = np.zeros((W, W, 3), np.uint8); im[lab == lab_a] = (30, 30, 30); im[lab == lab_b] = (130, 70, 130)
        im[fixed & ok] = (90, 160, 90); im[chg & A_new] = (0, 0, 255); im[chg & ~A_new] = (255, 200, 0)
        for xx in range(W):
            if np.isfinite(y[xx]): im[min(W - 1, int(y[xx])), xx] = (255, 255, 255)
        for j, xx in enumerate(range(ia, ib)): im[min(W - 1, max(0, int(ynew[j]))), xx] = (0, 255, 255)
        cv2.imwrite(dbg, im)
    d, added = relief.paint_h(d, pr, A_new, pr.H, lab_a, lab_out, may, ppm, t0=-10.0, m_out=0.02, m_in=0.0, deep=0.4,
                              ring_mm=0.3, out_faces=may & (L == lab_a), log=log)
    info = dict(changed_mm2=round(float(chg.sum()) / ppm ** 2, 3), faces_added=added, xa=xa, xb=xb,
                slopes=[round(float(s0), 2), round(float(s1), 2)])
    log(f"    notch curve: {info}")
    return d, info
