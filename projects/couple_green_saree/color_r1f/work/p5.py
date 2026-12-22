import numpy as np, sys
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
sys.path.insert(0, 'color_r1e'); import r1e, rv
PPM = 80; half = 2.6
ims = []
for s, ab in (('l', (-4.0, 1.6)), ('r', (4.0, 1.6))):
    A, B, h = np.load(f'color_r1f/work/brow_h_{s}.npy')
    ok = np.isfinite(h); h = np.where(ok, h, np.nanmin(h))
    for sig, rng in ((0.12, 0.04), (0.25, 0.08)):
        rel = h - ndi.gaussian_filter(h, sig * PPM)
        t = Image.fromarray(np.stack([np.clip((rel + rng) / (2 * rng) * 255, 0, 255).astype(np.uint8)] * 3, -1))
        d = ImageDraw.Draw(t)
        for ai in np.arange(-7, 7, 0.5):
            x = (ai - (ab[0] - half)) * PPM
            if 0 < x < t.width: d.line([(x, 0), (x, 6)], fill=(0, 0, 255)); d.text((x + 1, 8), f'{ai:.1f}', fill=(0, 0, 255))
        for bi in np.arange(-3, 5, 0.5):
            y = ((ab[1] + half) - bi) * PPM
            if 0 < y < t.height: d.line([(0, y), (6, y)], fill=(0, 140, 0)); d.text((8, y - 10), f'{bi:.1f}', fill=(0, 120, 0))
        ims.append(rv.label(t, f'{s} sig {sig}'))
rv.grid(ims, 2).save('color_r1f/work/p5.png')
