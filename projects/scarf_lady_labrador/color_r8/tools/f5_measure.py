"""f5_measure.py MESH.npz [OUT.json] : our own eye measurement in the r8 face frame (work/frame_r8.json), 100 px/mm label raster.
Per eye: iris radius (half the widest black run through the almond middle), iris centre vs the almond centre (midpoint of the outermost white
pixels on the iris row), white left / right of the iris on that row, almond W (white + iris extent on that row), opening H at the iris column
(lower edge of the iris/white to the upper lid, the lid interpolated from the white top at +-(r+0.12) mm), iris visible height, upper lash
width (black run above the top white pixel, columns outside the iris) p05 / mean / p95, black below the lower lid (should be 0)."""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fgrid
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"]
o, eu, ev, en = fgrid.frame(); PPM = 100
WIN = {"l (her right)": (-7.8, -1.2, -1.6, 1.5, -4.475, -0.145), "r (her left)": (3.4, 10.1, -1.1, 2.0, 6.725, 0.43)}
CH = {"l (her right)": ((-2.18, -0.35), (-6.77, -0.45)), "r (her left)": ((4.40, -0.03), (9.05, 0.38))}   # f3_eyes.py EYES corners (inner, outer)
C = V[F].mean(1) - o; keep = (np.abs(C @ eu) < 12) & (C @ ev > -4) & (C @ ev < 4) & (C @ en > -6)
out = {}
for name, (a0, a1, b0, b1, ac, bc) in WIN.items():
    g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, PPM); lab = np.where(g["fid"] >= 0, L[np.clip(g["fid"], 0, None)], -1)
    A = g["a"][0]; B = g["b"][:, 0]; jc = int(np.argmin(np.abs(A - ac)))
    best = None
    for i in np.flatnonzero(np.abs(B - bc) < 0.35):
        row = lab[i]
        if row[jc] != 1: continue
        l = jc; r = jc
        while l > 0 and row[l - 1] == 1: l -= 1
        while r < len(row) - 1 and row[r + 1] == 1: r += 1
        if best is None or r - l > best[2] - best[1]: best = (i, l, r)
    i, l, r = best; row = lab[i]; rad = (r - l + 1) / PPM / 2; icx = (A[l] + A[r]) / 2 - 0.5 / PPM + 0.5 / PPM
    wl = l
    while wl > 0 and row[wl - 1] == 2: wl -= 1
    wr = r
    while wr < len(row) - 1 and row[wr + 1] == 2: wr += 1
    almW = (wr - wl + 1) / PPM; almC = (A[wl] + A[wr]) / 2
    jI = int(round((icx - A[0]) * PPM)); col = lab[:, jI]; k = i
    while k < len(col) - 1 and col[k + 1] in (1, 2): k += 1
    lower = B[k]
    tops = []
    for dj in (-1, 1):
        jj = int(round((icx + dj * (rad + 0.12) - A[0]) * PPM)); c2 = lab[:, jj]; w = np.flatnonzero(c2 == 2)
        tops.append(B[w.min()] if len(w) else np.nan)
    upper = np.nanmean(tops); kk = i
    while kk > 0 and col[kk - 1] == 1: kk -= 1
    (pi, po) = CH[name]; dv = np.subtract(po, pi); dv = dv / np.linalg.norm(dv)          # along the chord (the almond's own axis), from the iris centre
    def run(sgn):
        t = 0.0; st = 1; n = {1: 0.0, 2: 0.0}
        while t < 4:
            t += 0.005; q = np.array([icx, B[i]]) + sgn * t * dv; jj = int((q[0] - A[0]) * PPM + 0.5); ii = int((B[0] - q[1]) * PPM + 0.5)
            if not (0 <= jj < lab.shape[1] and 0 <= ii < lab.shape[0]): break
            v = lab[ii, jj]
            if st == 1 and v == 1: n[1] += 0.005; continue
            st = 2
            if v == 2: n[2] += 0.005; continue
            break
        return n
    rin, rout = run(-1), run(1)
    zero = [round(float(A[j]), 2) for j in range(wl, wr + 1) if abs(A[j] - icx) >= rad + 0.08 and (lab[:, j] == 2).any() and lab[max((lab[:, j] == 2).argmax() - 1, 0), j] != 1]
    lash = []; below = 0.0
    for j in range(wl, wr + 1):
        if abs(A[j] - icx) < rad + 0.08: continue
        c2 = lab[:, j]; w = np.flatnonzero(c2 == 2)
        if not len(w): continue
        t = w.min(); n = 0
        while t - 1 - n >= 0 and c2[t - 1 - n] == 1: n += 1
        lash.append(n / PPM)
        bot = w.max(); m = 0
        while bot + 1 + m < len(c2) and c2[bot + 1 + m] == 1: m += 1
        below += m / PPM / PPM
    lash = np.array(lash)
    out[name] = dict(iris_r=round(rad, 3), iris_centre_a=round(icx, 3), iris_centre_b=round(B[i], 3), iris_off_from_almond_centre=round(icx - almC, 3),
                     white_left=round((l - wl) / PPM, 3), white_right=round((wr - r) / PPM, 3), almond_W_on_iris_row=round(almW, 3),
                     along_chord_iris_to_inner=round(rin[1], 3), along_chord_white_inner=round(rin[2], 3), along_chord_iris_to_outer=round(rout[1], 3), along_chord_white_outer=round(rout[2], 3),
                     no_lash_columns_a=[zero[0], zero[-1], len(zero)] if zero else [],
                     opening_H_at_iris=round(upper - lower, 3),
                     lash_p05=round(float(np.percentile(lash, 5)), 3), lash_mean=round(float(lash.mean()), 3), lash_p95=round(float(np.percentile(lash, 95)), 3),
                     black_under_lower_lid_mm2=round(below, 4))
k = list(out); d = {kk: round(out[k[0]][kk] - out[k[1]][kk], 3) for kk in out[k[0]] if kk not in ("iris_centre_a", "iris_centre_b", "no_lash_columns_a")}
out["L_minus_R"] = d
print(json.dumps(out, indent=1))
if len(sys.argv) > 2: json.dump(out, open(sys.argv[2], "w"), indent=1)

# r8d (FACE_LESSONS E10 / I2): iris width / eye width, % of the iris circle hidden under the upper lid (and the lower), white above the iris.
# Uses the DESIGNED circle (DISC env = t10_disc.py disc.json centres, IRIS_R radius) and each eye's corner-to-corner chord W (EYES corners);
# the upper / lower lid = the top / bottom of the white + iris pixels per column, the lids interpolated over the iris columns from the white
# just outside the iris.  "white above the iris" = white pixels above the iris top in the iris columns (should be ~0).
import os
if os.environ.get("DISC"):
    dj = json.load(open(os.environ["DISC"])); IR = float(os.environ.get("IRIS_R", 0.92)); add = {}
    for name, (a0, a1, b0, b1, ac, bc) in WIN.items():
        s = name[0]; ca, cb = dj[s]["disc_fit"]["a"], dj[s]["disc_fit"]["b"]
        (pi, po) = CH[name]; Wc = float(np.hypot(po[0] - pi[0], po[1] - pi[1]))
        g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, PPM); lab = np.where(g["fid"] >= 0, L[np.clip(g["fid"], 0, None)], -1); AA, BB = g["a"], g["b"]
        circ = np.hypot(AA - ca, BB - cb) < IR; vis = circ & (lab == 1); eyepx = (lab == 1) | (lab == 2)
        # per column of the circle: open span = white/iris pixels connected to the circle row band
        up_hid = lo_hid = 0; wab = 0
        for j in np.flatnonzero(circ.any(0)):
            col = circ[:, j]; ii = np.flatnonzero(col); vi = np.flatnonzero(vis[:, j])
            if not len(vi):
                up_hid += len(ii); continue
            top, bot = vi.min(), vi.max(); up_hid += int((ii < top).sum()); lo_hid += int((ii > bot).sum())
            wab += int(((lab[:, j] == 2) & (np.arange(len(col)) < top) & (np.arange(len(col)) >= top - int(0.3 * PPM))).sum())
        n = circ.sum()
        add[name] = dict(iris_d=round(2 * IR, 3), eye_W_chord=round(Wc, 3), d_over_W=round(2 * IR / Wc, 3), iris_visible_pct=round(100 * vis.sum() / n, 1),
                         hidden_upper_pct=round(100 * up_hid / n, 1), hidden_lower_pct=round(100 * lo_hid / n, 1), white_above_iris_mm2=round(wab / PPM / PPM, 4),
                         disc_centre=[ca, cb])
    print(json.dumps(add, indent=1))
    if len(sys.argv) > 2:
        out["r8d_iris"] = add; json.dump(out, open(sys.argv[2], "w"), indent=1)

# r8d: white on each side of the iris (FACE_LESSONS I2: >= 0.2 mm both sides): over the rows of the iris circle, the widest white run that
# touches the iris edge, toward the inner and toward the outer corner.
if os.environ.get("DISC"):
    ws = {}
    for name, (a0, a1, b0, b1, ac, bc) in WIN.items():
        s = name[0]; ca, cb = dj[s]["disc_fit"]["a"], dj[s]["disc_fit"]["b"]; (pi, po) = CH[name]; out_sign = np.sign(po[0] - pi[0])
        g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, PPM); lab = np.where(g["fid"] >= 0, L[np.clip(g["fid"], 0, None)], -1); AA = g["a"][0]; BB = g["b"][:, 0]
        best = {"inner": 0.0, "outer": 0.0}
        for i in np.flatnonzero(np.abs(BB - cb) < IR * 0.9):
            half = np.sqrt(max(IR * IR - (BB[i] - cb) ** 2, 0)); row = lab[i]
            for sgn in (-1, 1):
                j = int(round((ca + sgn * (half + 0.02) - AA[0]) * PPM)); n = 0
                while 0 <= j < len(row) and row[j] == 2: n += 1; j += sgn
                side = "outer" if sgn == out_sign else "inner"; best[side] = max(best[side], n / PPM)
        ws[name] = {k: round(v, 3) for k, v in best.items()}
    print("white beside the iris (widest row), mm:", json.dumps(ws))
    if len(sys.argv) > 2:
        out["r8d_white_sides"] = ws; json.dump(out, open(sys.argv[2], "w"), indent=1)
