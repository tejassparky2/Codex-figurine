"""Figure masks on a near-white background.

Measured on couple_key_v1: background and the gap between the figures read
251-255 in every channel; the white garments are shaded (sherwani panel p95
217, blouse sleeve p95 236) and never reach 252. So a plain cut at 250
separates them -- and, unlike a border flood fill, it also finds the ENCLOSED
gap between the bodies from kiss to hands, which is the edge that matters
most for fit. Only small holes (specular highlights) are filled.
"""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
def mask(path, tol=250, max_hole=400):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    m = a.min(2) < tol
    m = ndi.binary_opening(m, iterations=1)
    lab, n = ndi.label(m)
    if n > 1:
        sizes = ndi.sum(m, lab, range(1, n+1)); m = np.isin(lab, 1 + np.nonzero(sizes > 400)[0])
    holes = ndi.binary_fill_holes(m) & ~m
    hl, hn = ndi.label(holes)
    if hn:
        hs = ndi.sum(holes, hl, range(1, hn+1)); m = m | np.isin(hl, 1 + np.nonzero(hs <= max_hole)[0])
    return m
if __name__ == '__main__':
    import sys
    for p in sys.argv[1:]:
        m = mask(p); Image.fromarray((m*255).astype(np.uint8)).save(p.replace('.png', '_mask.png'))
        ys, xs = np.nonzero(m); print('%-40s fg %6d px  bbox x %d..%d y %d..%d' % (p, m.sum(), xs.min(), xs.max(), ys.min(), ys.max()))
