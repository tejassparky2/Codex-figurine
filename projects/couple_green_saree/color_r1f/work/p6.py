"""opening = region inside the lid margins: relief (h - gauss(h, SIG)) < THR, component of the eye centre; overlay."""
import numpy as np, sys, json
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
sys.path.insert(0, 'color_r1e'); import r1e, rv, ffcam, hmap
PPM = 120; HALF = 2.4; SIG = float(sys.argv[2]); THR = float(sys.argv[3])
z = r1e.load(sys.argv[1], 'bride'); V = z['V']; F = z['f'].astype(np.int64); cap = z['cap'].astype(bool)
o, eu, ev, en, _ = r1e.frame('bride')
lk = rv.Look(V, F, np.zeros(len(F), np.int16))
tiles = []; out = {}
for s, ab in (('l', (-4.15, -0.35)), ('r', (4.0, -0.35))):
    g = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=ab, half=HALF, ppm=PPM)
    h = g['h'].copy(); ok = np.isfinite(h); h[~ok] = np.nanmin(h)
    rel = h - ndi.gaussian_filter(h, SIG * PPM)
    A, B = g['a'], g['b']
    m = (rel < THR) & ok
    lb, _ = ndi.label(m); c0 = lb[np.unravel_index(np.argmin(np.hypot(A - ab[0], B - ab[1] - 0.05)), A.shape)]
    op = ndi.binary_fill_holes(lb == c0)
    op = ndi.binary_opening(op, iterations=3)
    lb, n = ndi.label(op); sz = ndi.sum(op, lb, range(1, n + 1)); op = lb == 1 + np.argmax(sz)
    cols = []
    for j in range(op.shape[1]):
        cc = op[:, j]
        if cc.sum() >= 2: cols.append([round(float(np.median(A[cc, j])), 3), round(float(B[cc, j].max()), 3), round(float(B[cc, j].min()), 3)])
    cols = np.array(cols)
    k = np.argmax(cols[:, 1] - cols[:, 2])
    out[s] = dict(a=[float(cols[:, 0].min()), float(cols[:, 0].max())], max_h=float(cols[k, 1] - cols[k, 2]), at_a=float(cols[k, 0]),
                  cols=cols.tolist())
    print(s, 'a %.2f..%.2f' % tuple(out[s]['a']), 'max height %.3f at a %.2f (top %.2f bot %.2f)' % (out[s]['max_h'], cols[k, 0], cols[k, 1], cols[k, 2]))
    for aq in np.linspace(cols[:, 0].min(), cols[:, 0].max(), 9):
        i = np.argmin(np.abs(cols[:, 0] - aq)); print('   a %.2f top %.2f bot %.2f' % tuple(cols[i]))
    c = ffcam.cam(o, eu, ev, en, ab, HALF, 2 * int(HALF * PPM), fov_deg=1.0)
    im = np.array(ffcam.shot(lk, c, mode='grey', ss=2))
    ed = op ^ ndi.binary_erosion(op, iterations=2); im[ed] = [255, 0, 0]
    tiles.append(rv.label(Image.fromarray(im), f'{s} sig {SIG} thr {THR}'))
    np.save(f'color_r1f/work/op_{s}.npy', np.stack([A, B, op.astype(float)]))
json.dump(out, open('color_r1f/work/p6.json', 'w'))
rv.grid(tiles, 2).save('color_r1f/work/p6.png')
