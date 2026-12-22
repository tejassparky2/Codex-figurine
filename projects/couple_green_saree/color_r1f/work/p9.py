"""brow pad (relief sig SIG > THR) outline (red) + current black labels outline (blue) over the grey sculpt."""
import numpy as np, json, sys
from scipy import ndimage as ndi
from PIL import Image
sys.path.insert(0, 'color_r1e'); import r1e, rv, ffcam, hmap
PPM = 80; SIG = float(sys.argv[1]); THR = float(sys.argv[2])
z = r1e.load('color_r1e/work/final/bride.npz', 'bride'); V = z['V']; F = z['f'].astype(np.int64); L = z['l'].astype(np.int64); cap = z['cap'].astype(bool)
o, eu, ev, en, _ = r1e.frame('bride')
lk = rv.Look(V, F, np.zeros(len(F), np.int16))
tiles = []; out = {}
for s, ab in (('l', (-4.0, 1.6)), ('r', (4.0, 1.6))):
    g = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=ab, half=2.6, ppm=PPM)
    A, B, h = g['a'], g['b'], g['h']
    ok = np.isfinite(h); hh = np.where(ok, h, np.nanmin(h))
    rel = hh - ndi.gaussian_filter(hh, SIG * PPM)
    m = (rel > THR) & ok & (B > 0.9) & (B < 3.3) & (np.abs(A) > 1.5) & (np.abs(A) < 7.0)
    m = ndi.binary_opening(m, iterations=2)
    lb, n = ndi.label(m); sz = ndi.sum(m, lb, range(1, n + 1)); pad = ndi.binary_fill_holes(lb == 1 + np.argmax(sz))
    np.save(f'color_r1f/work/pad_{s}.npy', np.stack([A, B, pad.astype(float)]))
    lab = np.where(g['fid'] >= 0, L[np.clip(g['fid'], 0, None)], -1)
    blk = (lab == 1) & (B > 0.9)
    c = ffcam.cam(o, eu, ev, en, ab, 2.6, int(2 * 2.6 * PPM), fov_deg=1.0)
    im = np.array(ffcam.shot(lk, c, mode='grey', ss=2))
    im[pad ^ ndi.binary_erosion(pad)] = [255, 0, 0]
    im[blk ^ ndi.binary_erosion(blk)] = [0, 0, 255]
    rows = []
    for j in range(0, A.shape[1], 8):
        cc = pad[:, j]
        if cc.sum() < 2: continue
        rows.append([round(float(np.median(A[cc, j])), 2), round(float(B[cc, j].max()), 3), round(float(B[cc, j].min()), 3)])
    out[s] = rows
    tiles.append(rv.label(Image.fromarray(im), f'{s} pad sig {SIG} thr {THR} (red) current black (blue)'))
    print(s, rows)
json.dump(out, open('color_r1f/work/p9.json', 'w'))
rv.grid(tiles, 2).save('color_r1f/work/p9.png')
