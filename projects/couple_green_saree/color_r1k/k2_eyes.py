"""r1k eyes (labels only, face frame a = right, b = up; semi-real C3: iris clipped by the lids, no catchlight).
Per eye from the r1j paint: white W, iris = black inside the opening, lash = black above it.  Upper lid U(a) = deg-4 fit
of the white top away from the iris, lower lid D(a) = fit of the opening bottom; iris circle = fit of the iris faces.
New: U' = U - DROP * bump(a) (lids lower), D' = D + RAISE * bump(a); opening narrowed by TRIM at each corner;
lash = band [U', U' + LASH(a)] from the new inner to the new outer corner, square ends (no wing);
white = opening outside the iris; anything of the old eye paint outside = skin.  Only faces that were eye paint
(white, or black in the eye box below the brow and not frame) change.  -> work/<who>_eyes.npy, eyes_<who>.json."""
import sys, json, os
import numpy as np
from numpy.polynomial import polynomial as P
from PIL import Image, ImageDraw
import k_common as kc
from k_common import hc

E = lambda k, d: float(os.environ.get(k, d))  # noqa
CFG = {"groom": dict(DROP=E("G_DROP", 0.30), RAISE=E("G_RAISE", 0.04), TRIM=E("G_TRIM", 0.12),
                     L_IN=E("G_LIN", 0.40), L_OUT=E("G_LOUT", 0.44)),
       "bride": dict(DROP=E("B_DROP", 0.16), RAISE=E("B_RAISE", 0.06), TRIM=E("B_TRIM", 0.10),
                     L_IN=E("B_LIN", 0.38), L_OUT=E("B_LOUT", 0.42))}
BIN = 0.04


def run(who, base_labels=None):
    z = kc.load_final(who); m = kc.masks(who, z)
    V, F = z["V"], z["f"]
    L0 = z["l"]
    L = L0.copy() if base_labels is None else base_labels.copy()
    a, b, h = kc.fabh(who, z)
    ar = hc.r1e.areas(V, F)
    cfg = CFG[who]; info = {}
    MAY = np.zeros(len(F), bool)
    for side, sgn in (("R", -1), ("L", 1)):
        wsel = (L0 == kc.WHITE) & (np.sign(a) == sgn) & (np.abs(a) < 9) & (b > -3) & (b < 1.5) & (np.abs(h) < 3)
        if wsel.sum() < 20:
            continue
        aw, bw = a[wsel], b[wsel]
        a_in, a_out = (aw.max(), aw.min()) if sgn < 0 else (aw.min(), aw.max())
        lo_a, hi_a = min(a_in, a_out), max(a_in, a_out)
        box = (a > lo_a - 0.9) & (a < hi_a + 0.9) & (b > bw.min() - 0.6) & (b < bw.max() + 1.1) & (np.abs(h) < 3)
        blk = box & (L0 == kc.BLACK) & ~m["frame"]
        # columns: white top / bottom
        ab = np.arange(lo_a, hi_a + BIN, BIN)
        k = np.clip(((a - lo_a) / BIN).astype(int), 0, len(ab) - 1)
        wt = np.full(len(ab), np.nan); wb = np.full(len(ab), np.nan)
        np.fmax.at(wt, k[wsel], b[wsel]); np.fmin.at(wb, k[wsel], b[wsel])
        # iris: black faces inside the white's vertical range (below the white top envelope)
        good = ~np.isnan(wt)
        # first lid fit on all white columns, then iris = black below that, then refit excluding iris columns
        # iris by scanlines: black faces between the white's left and right extent in the same b row
        RB = 0.03
        bmin, bmax = float(np.nanmin(wb)), float(np.nanmax(wt))
        rows = np.arange(bmin, bmax + RB, RB)
        iris = np.zeros(len(F), bool); hw_rows = []
        bi = np.flatnonzero(blk); wi = np.flatnonzero(wsel)
        rk_b = ((b[bi] - bmin) / RB).astype(int); rk_w = ((b[wi] - bmin) / RB).astype(int)
        for r in range(len(rows)):
            ww = wi[rk_w == r]
            if len(ww) < 4:
                continue
            wa = a[ww]; wa.sort()
            gaps = np.diff(wa); g = int(np.argmax(gaps))
            if gaps[g] < 0.25:
                continue
            gl, gr = wa[g], wa[g + 1]
            bb = bi[rk_b == r]; inn = bb[(a[bb] > gl) & (a[bb] < gr)]
            if len(inn):
                iris[inn] = True; hw_rows.append((rows[r] + RB / 2, (gr - gl) / 2, (gr + gl) / 2))
        hw = np.array(hw_rows)
        A_ = np.stack([np.ones(len(hw)), hw[:, 0]], 1); rhs = hw[:, 1] ** 2 + hw[:, 0] ** 2
        c0, c1 = np.linalg.lstsq(A_, rhs, rcond=None)[0]
        icb = float(c1 / 2); ir = float(np.sqrt(c0 + icb ** 2)); ica = float(np.median(hw[:, 2]))
        ia, ib = a[iris], b[iris]
        notiris = good & (np.abs(ab - ica) > ir + 0.08)
        cu = P.polyfit(ab[notiris], wt[notiris], 3)
        bot = wb.copy()
        ik = np.clip(((ia - lo_a) / BIN).astype(int), 0, len(ab) - 1)
        np.fmin.at(bot, ik, ib)
        gb = ~np.isnan(bot)
        cd = P.polyfit(ab[gb], bot[gb], 4)
        U = lambda x: P.polyval(x, cu); D = lambda x: P.polyval(x, cd)  # noqa
        # bump over the new opening
        mid = 0.5 * (lo_a + hi_a); half = 0.5 * (hi_a - lo_a)
        bump = lambda x: np.sqrt(np.clip(1 - ((x - mid) / half) ** 2, 0, 1))  # noqa
        n_lo, n_hi = lo_a + cfg["TRIM"], hi_a - cfg["TRIM"]
        Un = lambda x: U(x) - cfg["DROP"] * bump(x)  # noqa
        Dn = lambda x: D(x) + cfg["RAISE"] * bump(x)  # noqa
        # lash width: L_IN at the inner corner -> L_OUT at the outer
        def lash_w(x):
            q = np.clip((x - n_lo) / (n_hi - n_lo), 0, 1)
            if sgn < 0:
                q = 1 - q                     # R eye: inner corner is at hi_a
            return cfg["L_IN"] + (cfg["L_OUT"] - cfg["L_IN"]) * q
        # who may change: old eye paint = white in box, black in box below the brow zone (b < U + 1.0), not frame
        may = box & ((L0 == kc.WHITE) | ((L0 == kc.BLACK) & ~m["frame"] & (b < U(a) + 1.0))) & ~m["frame"]
        x = a[may]; y = b[may]
        inside_open = (x > n_lo) & (x < n_hi) & (y < Un(x)) & (y > Dn(x)) & (Un(x) - Dn(x) > 0.10)
        # keep the r1j iris cut: old black inside the fitted circle grown 0.12 mm (no new circle line)
        in_iris = (((x - ica) ** 2 + (y - icb) ** 2) <= (ir + 0.12) ** 2) & (L0[may] == kc.BLACK)
        in_lash = (x > n_lo) & (x < n_hi) & (y >= Un(x)) & (y < Un(x) + lash_w(x))
        new = np.full(len(x), kc.SKIN, np.int16)
        new[inside_open] = kc.WHITE
        new[inside_open & in_iris] = kc.BLACK
        new[in_lash] = kc.BLACK
        fi = np.flatnonzero(may)
        MAY[fi] = True
        L[fi] = new
        old = L0[fi]
        info[side] = dict(iris_centre_ab=[ica, icb], iris_r=ir, corners_a=[float(a_in), float(a_out)],
                          white_before_mm2=float(ar[(L0 == kc.WHITE) & box].sum()),
                          white_after_mm2=float(ar[fi[new == kc.WHITE]].sum()),
                          black_before_mm2=float(ar[fi[old == kc.BLACK]].sum()),
                          black_after_mm2=float(ar[fi[new == kc.BLACK]].sum()),
                          changed_faces=int((old != new).sum()), changed_mm2=float(ar[fi[old != new]].sum()),
                          opening_h_centre_before=float(U(ica) - D(ica)), opening_h_centre_after=float(Un(ica) - Dn(ica)),
                          iris_shown_frac=float(min(1.0, (Un(ica) - Dn(ica)) / (2 * ir))))
        # design picture (face frame, 120 px/mm)
        S = 120; x0, x1 = lo_a - 0.9, hi_a + 0.9; y0, y1 = bw.min() - 0.6, bw.max() + 1.1
        img = Image.new("RGB", (int((x1 - x0) * S), int((y1 - y0) * S)), (235, 200, 180)); dr = ImageDraw.Draw(img)
        X = lambda v: (v - x0) * S; Y = lambda v: (y1 - v) * S  # noqa
        cols = {0: (225, 185, 168), 1: (20, 20, 20), 2: (245, 245, 245)}
        bs = box & ~m["frame"]
        for j in np.flatnonzero(bs):
            pa = (V[F[j]] - hc.frame(who)[0]) @ hc.frame(who)[1]; pb = (V[F[j]] - hc.frame(who)[0]) @ hc.frame(who)[2]
            dr.polygon([(X(p), Y(q)) for p, q in zip(pa, pb)], fill=cols.get(int(L[j]), (255, 0, 255)))
        xs = np.linspace(lo_a, hi_a, 200)
        for fn, col in ((U, (255, 0, 0)), (D, (255, 0, 0)), (Un, (0, 160, 255)), (Dn, (0, 160, 255))):
            dr.line([(X(p), Y(fn(p))) for p in xs], fill=col, width=1)
        img.save(kc.WORK / f"eye_design_{who}_{side}.png")
    np.save(kc.WORK / f"{who}_eye_may.npy", MAY)
    return L, info


if __name__ == "__main__":
    for who in (sys.argv[1:] or ["groom", "bride"]):
        base = np.load(kc.WORK / f"{who}_brows.npy")
        L, info = run(who, base)
        np.save(kc.WORK / f"{who}_eyes.npy", L)
        json.dump(info, open(kc.WORK / f"eyes_{who}.json", "w"), indent=1)
        print(who, json.dumps(info, indent=1), flush=True)
