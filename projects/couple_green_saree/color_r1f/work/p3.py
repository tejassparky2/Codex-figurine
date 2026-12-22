import numpy as np, sys
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
sys.path.insert(0, 'color_r1e'); import r1e, rv, ffcam, hmap
PPM = 140; HALF = 2.3
z = r1e.load(sys.argv[1], 'bride'); V = z['V']; F = z['f'].astype(np.int64); L = z['l'].astype(np.int64); cap = z['cap'].astype(bool)
o, eu, ev, en, _ = r1e.frame('bride')
lk = rv.Look(V, F, np.zeros(len(F), np.int16))
ims = []
for ab in ((-4.2, -0.35), (4.0, -0.35)):
    g = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=ab, half=HALF, ppm=PPM)
    h = g['h'].copy(); ok = np.isfinite(h); h[~ok] = np.nanmin(h)
    rel = h - ndi.gaussian_filter(h, 0.3 * PPM)
    im = Image.fromarray(np.stack([np.clip((rel + 0.15) / 0.3 * 255, 0, 255).astype(np.uint8)] * 3, -1))
    for el in (0, 30, -30, 'rel'):
        if el == 'rel':
            t = im.copy()
        else:
            c = ffcam.cam(o, eu, ev, en, ab, HALF, int(2 * HALF * PPM), fov_deg=1.0, elev=el)
            t = ffcam.shot(lk, c, mode='grey', ss=2)
        d = ImageDraw.Draw(t)
        for ai in np.arange(-7, 7, 0.1):
            x = (ai - (ab[0] - HALF)) * PPM
            big = abs(ai * 2 - round(ai * 2)) < 1e-6
            if 0 < x < t.width:
                d.line([(x, 0), (x, t.height if big else 6)], fill=(0, 0, 255) if big else (0, 0, 200))
                if big: d.text((x + 1, 8), f'{ai:.1f}', fill=(0, 0, 255))
        for bi in np.arange(-3, 3, 0.1):
            y = ((ab[1] + HALF) - bi) * PPM
            big = abs(bi * 2 - round(bi * 2)) < 1e-6
            if 0 < y < t.height:
                d.line([(0, y), (t.width if big else 6, y)], fill=(0, 140, 0) if big else (0, 100, 0))
                if big: d.text((8, y - 10), f'{bi:.1f}', fill=(0, 120, 0))
        ims.append(rv.label(t, f'a{ab[0]} e{el}'))
rv.grid(ims, 2).save(sys.argv[2])
