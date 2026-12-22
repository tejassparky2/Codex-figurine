import numpy as np, sys
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
sys.path.insert(0, 'color_r1e'); import r1e, rv, ffcam, hmap
PPM = 80
z = r1e.load(sys.argv[1], 'bride'); V = z['V']; F = z['f'].astype(np.int64); L = z['l'].astype(np.int64); cap = z['cap'].astype(bool)
o, eu, ev, en, _ = r1e.frame('bride')
lk = rv.Look(V, F, np.zeros(len(F), np.int16)); lkc = rv.Look(V, F, L)
ims = []
for ab, half in (((-4.0, 1.6), 2.6), ((4.0, 1.6), 2.6)):
    g = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=ab, half=half, ppm=PPM)
    h = g['h'].copy(); ok = np.isfinite(h); h[~ok] = np.nanmin(h)
    rel = h - ndi.gaussian_filter(h, 0.4 * PPM)
    np.save(f'color_r1f/work/brow_h_{"l" if ab[0] < 0 else "r"}.npy', np.stack([g['a'], g['b'], g['h']]))
    im = Image.fromarray(np.stack([np.clip((rel + 0.12) / 0.24 * 255, 0, 255).astype(np.uint8)] * 3, -1))
    c = ffcam.cam(o, eu, ev, en, ab, half, int(2 * half * PPM), fov_deg=1.0)
    for t in (ffcam.shot(lk, c, mode='grey', ss=2), im, ffcam.shot(lkc, c, mode='flat', ss=2)):
        d = ImageDraw.Draw(t)
        for ai in np.arange(-7, 7, 0.5):
            x = (ai - (ab[0] - half)) * PPM
            if 0 < x < t.width:
                d.line([(x, 0), (x, t.height)], fill=(0, 0, 255)); d.text((x + 1, 8), f'{ai:.1f}', fill=(0, 0, 255))
        for bi in np.arange(-3, 5, 0.5):
            y = ((ab[1] + half) - bi) * PPM
            if 0 < y < t.height:
                d.line([(0, y), (t.width, y)], fill=(0, 140, 0)); d.text((8, y - 10), f'{bi:.1f}', fill=(0, 120, 0))
        ims.append(t)
rv.grid(ims, 3).save(sys.argv[2])
