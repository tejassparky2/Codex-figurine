"""brow_shape.py IN_s_masks.npz OUT.npz [head_max_mm=1.0] [tail_mm=0.45] : clean tapered brows on the sculpted pad.
Owner 2026-12-20 "Please fix girl eyebrows": the r3 relief brows were a flat bar cut square at the nose end with a hook (her right)
and a broken thin stroke (her left).  Keeps WHERE the brow sits (the clay pad = the r3 relief mask: its centre line, fitted with a
quadratic = the arch) and redraws HOW it looks: round head by the nose (full thickness for the first 30 %), straight taper to a
round tail of tail_mm (>= one 0.4 mm line).  Head = the end nearer the face midline (between the eyes)."""
import sys, numpy as np
from scipy import ndimage as ndi
z = np.load(sys.argv[1]); D = {k: z[k] for k in z.files}; xs, zs, P = D["xs"], D["zs"], int(D["PPM"])
HM = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0; TT = float(sys.argv[4]) if len(sys.argv) > 4 else .45
X, Z = np.meshgrid(xs, zs)
eL = X[D["whiteL"]].mean(); eR = X[D["whiteR"]].mean(); mid = (eL + eR) / 2
for s in "LR":
    b = D["brow" + s]; cols = np.flatnonzero(b.any(0)); x = xs[cols]
    c = np.array([zs[b[:, j]].mean() for j in cols]); t = np.array([b[:, j].sum() / P for j in cols])
    lo, hi = np.percentile(x, [1, 99]); k = (x >= lo) & (x <= hi); pc = np.polyfit(x[k], c[k], 2)
    head = hi if abs(hi - mid) < abs(lo - mid) else lo; tail = lo if head == hi else hi
    th = min(HM, float(np.median(t[k & (np.abs(x - head) < .3 * abs(hi - lo))])))
    u = np.clip((X - head) / (tail - head), 0, 1); w = np.where(u < .3, th, th + (TT - th) * (u - .3) / .7)
    cz = np.polyval(pc, X); ends = [(head, th / 2), (tail, TT / 2)]
    ex = {e: e + (r if e == lo else -r) for e, r in ends}                # cap centres, one radius inside each end
    inx = (X - ex[lo]) * (ex[hi] - X) >= 0
    m = inx & (np.abs(Z - cz) <= w / 2)
    for e, r in ends: m |= (X - ex[e]) ** 2 + (Z - np.polyval(pc, ex[e])) ** 2 <= r * r   # round ends
    m = ndi.gaussian_filter(m.astype(float), .04 * P) > .5
    print(s, "head x %.2f tail x %.2f thick %.2f -> %.2f mm, area %.2f -> %.2f mm2" % (head, tail, th, TT, b.sum() / P**2, m.sum() / P**2))
    D["brow" + s] = m
np.savez_compressed(sys.argv[2], **D)
