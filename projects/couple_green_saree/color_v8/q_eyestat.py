"""PORT q-round: eye width / interocular from a p_cmp sheet tile (y0 row): white px extent per eye, iris centre =
black px centroid inside the white's row band.  usage: q_eyestat.py sheet.jpg col [col ...]"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(float)
T = im.shape[1] // 4
for col in map(int, sys.argv[2:]):
    t = im[:T, col * T:(col + 1) * T]
    mx, mn = t.max(2), t.min(2)
    white = (mn > 185) & (mx - mn < 30)
    white[:int(T * 0.35)] = False; white[int(T * 0.65):] = False
    white[:, :int(T * 0.12)] = False; white[:, int(T * 0.88):] = False
    lb, n = ndi.label(white); sz = ndi.sum(white, lb, range(1, n + 1))
    keep = np.argsort(-sz)[:6] + 1
    out = []
    for side in (0, 1):
        m = np.zeros_like(white)
        for k in keep:
            ys, xs = np.nonzero(lb == k)
            if sz[k - 1] < 40: continue
            if (xs.mean() < T / 2) == (side == 0): m |= lb == k
        ys, xs = np.nonzero(m)
        y0, y1 = ys.min(), ys.max()
        band = t[y0:y1 + 1, xs.min():xs.max() + 1].max(2) < 70
        by, bx = np.nonzero(band)
        out.append(dict(x0=int(xs.min()), x1=int(xs.max()), w=int(xs.max() - xs.min()), h=int(y1 - y0),
                        iris_x=float(bx.mean() + xs.min()) if len(bx) else np.nan))
    l, r = out; iod = r["iris_x"] - l["iris_x"]
    print(sys.argv[1], "col", col, "eye white W px L/R", l["w"], r["w"], "H", l["h"], r["h"], "iris dist", round(iod, 1),
          "W/IOD %.3f %.3f" % (l["w"] / iod, r["w"] / iod))
