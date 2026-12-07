"""r1c bangles by SHAPE (PROVEN C6: wrist-axis fit + groove bands), so the gold/green bands follow the sculpted bangle
ridges instead of the texture's wobbly bands.  Per wrist:
  1. axis = least-present normal direction of the gold faces near the stack (bangle_fit2 method), circle fit across it;
  2. radial profile r(t) along the axis (median of the outer surface per 0.08 mm bin, smoothed);
  3. grooves = local minima of r(t) -> one segment per bangle; each segment keeps the colour (gold or green) its faces
     already have the most (the r1b design order), so only the band EDGES move, onto the grooves;
  4. only faces that are gold/green, on the bangle stack (t inside the stack, r >= wrist radius - 0.2 and r <= outer
     radius + 0.3) change; skin, saree, protected faces never.
Then csmooth 3|4 (sigma 0.35) in the stack ball cleans the face-resolution sawtooth along each groove.
usage: c13_bangles.py in.npz in_prot.npy out.npz out_prot.npy [--dry]"""
import sys, json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import c4_spot as S
import r6

WRISTS = {"right": [15.0, -31.0, 114.0], "left": [-1.0, -25.5, 112.5]}
R_BALL = 6.5
dry = "--dry" in sys.argv
d = S.load(sys.argv[1], sys.argv[2])
V, F, L = d["v"], d["f"], d["l"].copy()
cen = V[F].mean(1)
N, A = r6.normals(V, F)
rep = {}
for name, ctr in WRISTS.items():
    ctr = np.asarray(ctr, float)
    near = np.flatnonzero(np.linalg.norm(cen - ctr, axis=1) < R_BALL)
    g = near[L[near] == 3]
    C = (N[g] * A[g, None]).T @ N[g]
    w_, V_ = np.linalg.eigh(C); ax = V_[:, 0]
    e1 = np.cross(ax, [1, 0, 0] if abs(ax[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    P = cen[g] - ctr; u = np.c_[P @ e1, P @ e2]
    q = least_squares(lambda q: np.hypot(u[:, 0] - q[0], u[:, 1] - q[1]) - q[2], [0, 0, 3.0], loss="soft_l1",
                      f_scale=0.2).x
    a0 = ctr + q[0] * e1 + q[1] * e2
    W = cen[near] - a0; t = W @ ax; r = np.linalg.norm(W - np.outer(t, ax), axis=1)
    isg = L[near] == 3; isb = np.isin(L[near], [3, 4])
    t_lo, t_hi = np.percentile(t[isg], [1, 99])
    # outer-surface radius per bin: the 80th percentile of r of gold/green faces facing outward
    radial = np.einsum("ij,ij->i", N[near], (W - np.outer(t, ax)) / np.maximum(r, 1e-9)[:, None])
    outer = isb & (radial > 0.5)
    bins = np.arange(t_lo - 0.4, t_hi + 0.4, 0.08)
    prof = np.full(len(bins) - 1, np.nan)
    for k in range(len(bins) - 1):
        m = outer & (t >= bins[k]) & (t < bins[k + 1])
        if m.sum() >= 5:
            prof[k] = np.percentile(r[m], 80)
    ok = np.isfinite(prof)
    pf = np.interp(np.arange(len(prof)), np.flatnonzero(ok), prof[ok])
    ps = gaussian_filter1d(pf, 1.5)
    mids = 0.5 * (bins[:-1] + bins[1:])
    mins = [k for k in range(1, len(ps) - 1) if ps[k] < ps[k - 1] and ps[k] <= ps[k + 1]
            and ps[k] < max(ps[max(0, k - 6):k + 7]) - 0.04]
    cuts = [float(mids[k]) for k in mins]
    r_in = float(np.percentile(r[isg], 5)); r_out = float(np.percentile(r[isg], 99))
    stack = isb & (t >= t_lo - 0.3) & (t <= t_hi + 0.3) & (r >= r_in - 0.2) & (r <= r_out + 0.3) \
        & ~d["protect"][near] & ~d["cap"][near]
    seg = np.searchsorted(cuts, t)
    newL = L[near].copy()
    segs = []
    for s in range(len(cuts) + 1):
        m = stack & (seg == s)
        if not m.any():
            continue
        ag = A[near][m & (L[near] == 3)].sum(); an = A[near][m & (L[near] == 4)].sum()
        col = 3 if ag >= an else 4
        newL[m] = col
        lo = cuts[s - 1] if s > 0 else None; hi = cuts[s] if s < len(cuts) else None
        segs.append({"t": [None if lo is None else round(lo, 2), None if hi is None else round(hi, 2)],
                     "colour": "gold" if col == 3 else "green", "gold_mm2": round(float(ag), 2),
                     "green_mm2": round(float(an), 2)})
    ch = newL != L[near]
    rep[name] = {"axis": ax.round(3).tolist(), "axis_point": a0.round(2).tolist(), "wrist_r": round(float(q[2]), 2),
                 "r_in": round(r_in, 2), "r_out": round(r_out, 2), "t": [round(float(t_lo), 2), round(float(t_hi), 2)],
                 "grooves": [round(c, 2) for c in cuts], "segments": segs,
                 "changed_faces": int(ch.sum()), "changed_mm2": round(float(A[near][ch].sum()), 3),
                 "profile": [[round(float(m_), 2), round(float(p_), 3)] for m_, p_ in zip(mids, ps)]}
    L[near] = newL
    print(name, json.dumps({k: v for k, v in rep[name].items() if k != "profile"}))
json.dump(rep, open(H / "work/bangles_c13.json", "w"), indent=1)
if not dry:
    d["l"] = L
    spots = [{"id": f"B8_bangles_{n}_csmooth", "p": c, "r": R_BALL, "a": 3, "b": 4,
              "ops": [{"op": "speck", "labels": [3, 4], "max_mm2": 0.15},
                      {"op": "csmooth", "a": 3, "b": 4, "sigma": 0.35},
                      {"op": "speck", "labels": [3, 4], "max_mm2": 0.1}]} for n, c in WRISTS.items()]
    d, r2 = S.run(d, spots)
    S.save(sys.argv[3], sys.argv[4], d)
    print(json.dumps(r2, default=str)[:600])
