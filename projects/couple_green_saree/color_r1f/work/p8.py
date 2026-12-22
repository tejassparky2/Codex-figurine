"""brow pad outline from the sculpt: relief (sig 0.25) > THR inside the brow window, biggest component; per column
top / bottom / centre / width."""
import numpy as np, json, sys
from scipy import ndimage as ndi
PPM = 80; THR = float(sys.argv[1]) if len(sys.argv) > 1 else 0.02
out = {}
for s in 'lr':
    A, B, h = np.load(f'color_r1f/work/brow_h_{s}.npy')
    ok = np.isfinite(h); hh = np.where(ok, h, np.nanmin(h))
    rel = hh - ndi.gaussian_filter(hh, 0.25 * PPM)
    m = (rel > THR) & ok & (B > 0.85) & (B < 3.3) & (np.abs(A) > 1.4) & (np.abs(A) < 7.0)
    lb, n = ndi.label(m); sz = ndi.sum(m, lb, range(1, n + 1)); pad = lb == 1 + np.argmax(sz)
    pad = ndi.binary_fill_holes(pad)
    np.save(f'color_r1f/work/pad_{s}.npy', pad)
    rows = []
    for j in range(0, A.shape[1], 4):
        c = pad[:, j]
        if c.sum() < 2: continue
        a = float(np.median(A[c, j])); t, b_ = float(B[c, j].max()), float(B[c, j].min())
        rows.append([round(a, 2), round(t, 3), round(b_, 3), round((t + b_) / 2, 3), round(t - b_, 3)])
    out[s] = rows
    print(s, 'a top bottom centre height')
    for r in rows[::3]: print('  ', r)
json.dump(out, open('color_r1f/work/p8.json', 'w'))
