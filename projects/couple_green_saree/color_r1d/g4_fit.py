"""r1d G4a: bride bangle stacks, wrist-axis fit as a SURFACE OF REVOLUTION (each face normal lies in the plane through
the axis: a . ((p - c) x n) = 0, robust least squares), then the radial profile r(t) of the outward faces.
usage: g4_fit.py bride.npz out.json   (PART frame; also writes work/g4_profile_<wrist>.png)"""
import sys, json
import numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
from PIL import Image, ImageDraw

WRISTS = {"right": [15.0, -31.0, 114.0], "left": [-1.0, -25.5, 112.5]}
AX0 = {"right": [-0.107, -0.924, 0.368], "left": [0.011, -0.313, 0.95]}
R_BALL = 7.0
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]
C = V[F].mean(1)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(n, axis=1)
N = n / np.maximum(2 * A, 1e-12)[:, None]


def basis(a):
    a = a / np.linalg.norm(a)
    e1 = np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1)
    return a, e1, np.cross(a, e1)


def axis_from(q, a0, c0):
    _, e1, e2 = basis(a0)
    a = a0 + q[0] * e1 + q[1] * e2; a /= np.linalg.norm(a)
    c = c0 + q[2] * e1 + q[3] * e2
    return a, c


rep = {}
for name, ctr in WRISTS.items():
    ctr = np.asarray(ctr, float)
    near = np.flatnonzero(np.linalg.norm(C - ctr, axis=1) < R_BALL)
    g0 = near[L[near] == 3]
    Cm = (N[g0] * A[g0, None]).T @ N[g0]; a0 = np.linalg.eigh(Cm)[1][:, 0]
    rep_a0 = a0.copy()
    sel = g0
    for it in range(3):
        P, Nn, w = C[sel], N[sel], np.sqrt(A[sel])

        def res(q):
            a, c = axis_from(q, a0, ctr)
            return w * np.einsum("ij,j->i", np.cross(P - c, Nn), a)
        q = least_squares(res, np.zeros(4), loss="soft_l1", f_scale=0.05 * np.median(w), bounds=([-0.4, -0.4, -2, -2], [0.4, 0.4, 2, 2])).x
        a, c = axis_from(q, a0, ctr)
        # re-select: faces near the bangle radius band (gold + green), outliers out
        W = C[near] - c; t = W @ a; r = np.linalg.norm(W - np.outer(t, a), axis=1)
        g = np.isin(L[near], [3, 4]) & (np.abs(t) < 5.5)
        rg = r[L[near] == 3]
        r_lo, r_hi = np.percentile(rg, 5), np.percentile(rg, 97)
        sel = near[g & (r > r_lo - 0.3) & (r < r_hi + 0.3)]
        a0, ctr = a, c
        print(name, it, a.round(3), c.round(2))
    W = C[near] - c; t = W @ a; R_ = W - np.outer(t, a); r = np.linalg.norm(R_, axis=1)
    radial = np.einsum("ij,ij->i", N[near], R_ / np.maximum(r, 1e-9)[:, None])
    band = np.isin(L[near], [3, 4]) & (r > r_lo - 0.3) & (r < r_hi + 0.5)
    outer = band & (radial > 0.6)
    t_lo, t_hi = np.percentile(t[band & (L[near] == 3)], [0.5, 99.5])
    bins = np.arange(t_lo - 0.6, t_hi + 0.6, 0.04)
    prof = np.full(len(bins) - 1, np.nan); cnt = np.zeros(len(bins) - 1)
    for k in range(len(bins) - 1):
        m = outer & (t >= bins[k]) & (t < bins[k + 1])
        cnt[k] = m.sum()
        if m.sum() >= 4:
            prof[k] = np.percentile(r[m], 90)
    ok = np.isfinite(prof)
    pf = np.interp(np.arange(len(prof)), np.flatnonzero(ok), prof[ok])
    ps = gaussian_filter1d(pf, 1.0)
    mids = 0.5 * (bins[:-1] + bins[1:])
    fit_res = np.abs(np.einsum("ij,j->i", np.cross(C[sel] - c, N[sel]), a))
    rep[name] = {"axis": a.round(4).tolist(), "c": c.round(3).tolist(), "t": [round(float(t_lo), 2), round(float(t_hi), 2)],
                 "r_band": [round(float(r_lo), 2), round(float(r_hi), 2)], "fit_med_mm": round(float(np.median(fit_res)), 3),
                 "profile": [[round(float(m_), 3), round(float(p_), 3), int(c_)] for m_, p_, c_ in zip(mids, ps, cnt)]}
    # plot
    Wd, Hd = 900, 300
    im = Image.new("RGB", (Wd, Hd), "white"); d = ImageDraw.Draw(im)
    rmin, rmax = np.nanmin(ps), np.nanmax(ps)
    X = lambda tt: int((tt - mids[0]) / (mids[-1] - mids[0]) * (Wd - 20) + 10)
    Y = lambda rr: int(Hd - 10 - (rr - rmin) / max(rmax - rmin, 1e-6) * (Hd - 20))
    pts = [(X(m_), Y(p_)) for m_, p_ in zip(mids, ps)]
    d.line(pts, fill=(0, 0, 0), width=2)
    # colour of the outer faces per bin (gold vs green share)
    for k in range(len(mids)):
        m = outer & (t >= bins[k]) & (t < bins[k + 1])
        if m.any():
            gshare = (L[near][m] == 3).mean()
            d.rectangle((X(mids[k]) - 2, 0, X(mids[k]) + 2, 12), fill=(int(255 * gshare), int(200 * gshare + 180 * (1 - gshare)), int(50 * gshare + 30 * (1 - gshare))))
    for tt in np.arange(np.ceil(mids[0]), mids[-1], 1.0):
        d.line([(X(tt), Hd - 10), (X(tt), Hd - 2)], fill=(200, 0, 0)); d.text((X(tt) + 2, Hd - 22), f"{tt:.0f}", fill=(200, 0, 0))
    im.save(f"work/g4_profile_{name}.png")
    print(name, {k: v for k, v in rep[name].items() if k != "profile"})
json.dump(rep, open(sys.argv[2], "w"), indent=1)
