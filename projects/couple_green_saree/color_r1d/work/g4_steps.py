import sys, json
import numpy as np
from scipy.ndimage import gaussian_filter1d
z = np.load("work/bride_in.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]
fit = json.load(open("work/bride_g4x.npz.json"))
WR = {"right": [15.0, -31.0, 114.0], "left": [-1.0, -25.5, 112.5]}
C = V[F].mean(1)
out = {}
for name in WR:
    a = np.array(fit[name]["axis"]); e1 = np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1)
    cp = np.array(fit[name]["axis_point_perp"]); cu = np.array([cp @ e1, cp @ e2]); rg = fit[name]["groove_r"]
    cand = np.array(fit[name]["cand_t"])
    near = np.flatnonzero(np.linalg.norm(C - WR[name], axis=1) < 8)
    W = C[near]; t = W @ a; uu = np.c_[W @ e1, W @ e2] - cu; r = np.linalg.norm(uu, axis=1); th = np.degrees(np.arctan2(uu[:, 1], uu[:, 0]))
    tb = np.arange(cand.min() - 1.5, cand.max() + 1.5, 0.02); mids = (tb[1:] + tb[:-1]) / 2
    profs = []
    for s0 in range(-180, 180, 30):
        m = (th >= s0) & (th < s0 + 30) & (r > rg - 1.5) & (r < rg + 2) & np.isin(L[near], [0, 3, 4])
        if m.sum() < 300: continue
        it = np.digitize(t[m], tb) - 1; p = np.full(len(mids), np.nan)
        for k in range(len(mids)):
            q = r[m][it == k]
            if len(q) >= 2: p[k] = q.max()
        if np.isfinite(p).mean() < 0.6: continue
        base = np.nanmedian(p); profs.append(p - base)
    P = np.nanmedian(np.array(profs), 0); ok = np.isfinite(P)
    P = np.interp(np.arange(len(P)), np.flatnonzero(ok), P[ok]); P = gaussian_filter1d(P, 1.0)
    out[name] = {"mids": mids.round(3).tolist(), "prof": P.round(3).tolist(), "n_sectors": len(profs)}
    print(name, len(profs))
    s = "".join("#" if v > 0.25 else ("+" if v > 0.0 else ("-" if v > -0.25 else ".")) for v in P)
    for i in range(0, len(s), 100): print(round(mids[i], 2), s[i:i + 100])
json.dump(out, open("work/g4_steps.json", "w"))
