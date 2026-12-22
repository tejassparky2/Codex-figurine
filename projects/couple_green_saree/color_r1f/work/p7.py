import numpy as np, json
from scipy import ndimage as ndi
PPM = 120; out = {}
for s in 'lr':
    A, B, h = np.load(f'color_r1f/work/eye_h_{s}.npy')
    ok = np.isfinite(h); h = np.where(ok, h, np.nan)
    hs = ndi.gaussian_filter(np.nan_to_num(h, nan=-1), 0.02 * PPM)
    db = -np.gradient(hs, axis=0) * PPM  # rows go down in b; d h / d b... rows increase -> b decreases
    # dh/db = -(dh/drow)*PPM ... upper margin: going DOWN (b decreasing) h drops -> dh/db > 0 large
    rows = []
    for j in range(0, A.shape[1], 6):
        a = np.nanmedian(A[:, j]); bb = B[:, j]; g_ = db[:, j]; hh = hs[:, j]
        win = (bb > -0.6) & (bb < 0.8)
        if not win.any(): continue
        i = np.flatnonzero(win)[np.argmax(g_[win])]
        up, gup = bb[i], g_[i]
        wl = (bb > -1.3) & (bb < up - 0.2)
        il = np.flatnonzero(wl)[np.argmin(hh[wl])] if wl.any() else None
        # lower margin: first b below the crease min where h rises by 50% of (lid max - min)
        lo = np.nan; lidmax = np.nan
        if il is not None:
            below = np.flatnonzero((bb < bb[il]) & (bb > bb[il] - 0.45))
            if len(below):
                k = below[np.argmax(hh[below])]; lidmax = hh[k] - hh[il]
                mid = hh[il] + 0.5 * (hh[k] - hh[il]); seg = below[below <= k] if k > il else below
                cand = [r for r in range(il, k + 1) if hh[r] >= mid]
                lo = bb[cand[0]] if cand else np.nan
        rows.append([round(float(a), 2), round(float(up), 3), round(float(gup), 2), round(float(bb[il]) if il is not None else np.nan, 3), round(float(lo), 3), round(float(lidmax), 3)])
    out[s] = rows
    print(s, 'a, upper margin b, slope, crease b, lower margin b, lower lid rise')
    for r in rows: print('  ', r)
json.dump(out, open('color_r1f/work/p7.json', 'w'))
