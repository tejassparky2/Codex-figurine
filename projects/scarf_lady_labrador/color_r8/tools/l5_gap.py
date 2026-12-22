"""l5_gap.py MESH.npz [PPM=200] : r8l gate 'skin inside the opening' in the face frame.  Per eye, per column between the corners: skin pixels
between the lowest pixel of the lash band (topmost black run) and the eye (white / iris) below it = skin between the band and the white;
plus the corner reach: band end a vs white end a at each corner (white short of the band end > 0.05 mm = skin left in the corner)."""
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
PPM = int(sys.argv[2]) if len(sys.argv) > 2 else 200
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); keep = np.linalg.norm(C - o, axis=1) < 16; out = {}
for s, (a0, a1, b0, b1) in {"l (her right)": (-7.0, -1.8, -1.2, 1.3), "r (her left)": (3.9, 9.5, -0.8, 1.6)}.items():
    g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, PPM); lab = np.where(g["fid"] >= 0, L[np.clip(g["fid"], 0, None)], -1); A = g["a"][0]
    gap = 0; cols = []; bandc = []; eyec = []
    for j in range(len(A)):
        c = lab[:, j]; bk = np.flatnonzero(c == 1); ey = np.flatnonzero((c == 1) | (c == 2))
        if len(bk): bandc.append(A[j])
        if (c == 2).any(): eyec.append(A[j])
        if not len(bk): continue
        t = bk.min(); b = t
        while b + 1 < len(c) and c[b + 1] == 1: b += 1
        k = b + 1; n = 0
        while k < len(c) and c[k] == 0: n += 1; k += 1
        if k < len(c) and c[k] == 2 and n > 0: gap += n; cols.append(round(float(A[j]), 2))
    lo, hi = min(bandc), max(bandc); wl, wh = min(eyec), max(eyec)
    out[s] = dict(skin_between_band_and_white_mm2=round(gap / PPM ** 2, 4), columns=len(cols), at_a=[cols[0], cols[-1]] if cols else [],
                  band_a=[round(lo, 3), round(hi, 3)], white_a=[round(wl, 3), round(wh, 3)], white_short_of_band_end_mm=[round(wl - lo, 3), round(hi - wh, 3)])
print(json.dumps(out, indent=1))
