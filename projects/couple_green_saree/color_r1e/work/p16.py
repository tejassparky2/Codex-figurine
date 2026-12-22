import sys, os, numpy as np
sys.path.insert(0, 'color_r1e'); import r1e, hmap
z = r1e.load(sys.argv[1], "bride"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"]; cap = z["cap"].astype(bool)
o, eu, ev, en, _ = r1e.frame("bride")
g = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=(0.0, 0.0), half=7.0, ppm=50)
fid = g["fid"]; Lg = np.where(fid >= 0, L[np.clip(fid, 0, None)], -1)
A, B = g["a"], g["b"]
for side, (a0, a1) in (("viewer-left", (-7, -1.5)), ("viewer-right", (1.5, 7))):
    print(side)
    W = Lg.shape[1]
    for j in range(W):
        col = (A[:, j]); ok = np.isfinite(col)
        if not ok.any(): continue
        am = np.nanmedian(col)
        if not (a0 < am < a1): continue
        bb = B[:, j]; lab = Lg[:, j]
        win = np.isfinite(bb) & (bb > -2.0) & (bb < 1.6)
        nk = win & (lab == 1); wh = win & (lab == 2)
        if j % 3: continue
        s = f" a={am:+.2f}"
        if nk.any(): s += f" black b {bb[nk].min():+.2f}..{bb[nk].max():+.2f}"
        if wh.any(): s += f" white b {bb[wh].min():+.2f}..{bb[wh].max():+.2f}"
        print(s)
