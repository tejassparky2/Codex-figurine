"""Register each isolated figure to the approved couple image, then measure
what is left.

A uniform shift or scale of a cut-out does not matter -- the 3D models are
placed by fitting them to the KEY image. What matters is SHAPE: after the best
similarity fit (scale + translation), how far does each figure's free outline
still sit from the key's outline?

Free outline = outline pixels more than 40 px from the partner's cut-out (those
were hidden or shared in the key, so the key has no true edge there).
"""
import sys, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from masks import mask
K, B, G = sys.argv[1:4]; OUT = sys.argv[4] if len(sys.argv) > 4 else 'images/registered.png'
mk, mb, mg = mask(K), mask(B), mask(G)
edge = lambda m: m & ~ndi.binary_erosion(m)
H_px = np.ptp(np.nonzero(mk)[0]); mmpx = 150.0/H_px
dk = ndi.distance_transform_edt(~edge(mk))                 # distance to the key outline
def free_pts(own, other):
    e = edge(own) & ~ndi.binary_dilation(other, iterations=40)
    ys, xs = np.nonzero(e); return np.stack([xs, ys], 1).astype(float)
def fit(P):
    c = P.mean(0); best = (1e9, None)
    def cost(s, dx, dy):
        Q = (P - c)*s + c + [dx, dy]
        x = np.clip(np.round(Q[:,0]).astype(int), 0, dk.shape[1]-1); y = np.clip(np.round(Q[:,1]).astype(int), 0, dk.shape[0]-1)
        return np.median(dk[y, x])
    for s in np.arange(0.94, 1.061, 0.01):
        for dx in range(-48, 49, 4):
            for dy in range(-48, 49, 4):
                v = cost(s, dx, dy)
                if v < best[0]: best = (v, (s, dx, dy))
    s0, dx0, dy0 = best[1]
    for s in np.arange(s0-0.01, s0+0.0101, 0.002):
        for dx in range(dx0-4, dx0+5):
            for dy in range(dy0-4, dy0+5):
                v = cost(s, dx, dy)
                if v < best[0]: best = (v, (s, dx, dy))
    s, dx, dy = best[1]; Q = (P - c)*s + c + [dx, dy]
    x = np.clip(np.round(Q[:,0]).astype(int), 0, dk.shape[1]-1); y = np.clip(np.round(Q[:,1]).astype(int), 0, dk.shape[0]-1)
    return (s, dx, dy, c), dk[y, x], Q
res = {}
vis = np.full(mk.shape + (3,), 255, np.uint8); vis[ndi.binary_dilation(edge(mk))] = (0,0,0)
for name, own, other, col in (('bride', mb, mg, (30,80,255)), ('groom', mg, mb, (230,30,30))):
    P = free_pts(own, other)
    (s, dx, dy, c), d, Q = fit(P)
    print('\n%s: best fit scale %.3f, shift (%+d, %+d) px  =  (%+.2f, %+.2f) mm' % (name.upper(), s, dx, dy, dx*mmpx, dy*mmpx))
    print('   residual on free outline: median %.1f px (%.2f mm), 95%% %.1f px (%.2f mm), max %.1f px'
          % (np.median(d), np.median(d)*mmpx, np.percentile(d,95), np.percentile(d,95)*mmpx, d.max()))
    ys = Q[:,1]
    bands = {}
    for lo, hi, nm in ((0,330,'head'),(330,700,'chest/arms'),(700,900,'waist/hands'),(900,1250,'skirt'),(1250,1600,'hem/feet')):
        m = (ys >= lo) & (ys < hi)
        if m.any():
            bands[nm] = float(np.percentile(d[m],95))
            print('   %-12s 95%% %5.1f px (%.2f mm)   max %5.1f px' % (nm, np.percentile(d[m],95), np.percentile(d[m],95)*mmpx, d[m].max()))
    x = np.clip(np.round(Q[:,0]).astype(int), 0, mk.shape[1]-1); y = np.clip(np.round(Q[:,1]).astype(int), 0, mk.shape[0]-1)
    vis[y, x] = col
    res[name] = {'scale': s, 'dx': dx, 'dy': dy, 'median_mm': float(np.median(d)*mmpx), 'p95_mm': float(np.percentile(d,95)*mmpx), 'bands_px': bands}
Image.fromarray(vis).save(OUT)
json.dump(res, open(OUT.replace('.png', '.json'), 'w'), indent=2)
print('\nmm per px %.3f' % mmpx)
