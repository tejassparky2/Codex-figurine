"""probe: bride sculpt round eyes/brows in her face frame, grey + flat with a mm ruler (a right, b up)."""
import numpy as np, sys
from PIL import Image, ImageDraw
sys.path.insert(0, 'color_r1e'); import r1e, rv, ffcam
PPM = int(sys.argv[2]) if len(sys.argv) > 2 else 100
z = r1e.load(sys.argv[1], 'bride'); V = z['V']; F = z['f'].astype(np.int64); L = z['l'].astype(np.int64)
o, eu, ev, en, _ = r1e.frame('bride')
lk = rv.Look(V, F, L)
def ruler(im, ab, half, step=0.25):
    d = ImageDraw.Draw(im)
    for ai in np.arange(-9, 9, step):
        x = (ai - (ab[0] - half)) * PPM
        if 0 < x < im.width:
            big = abs(ai * 2 - round(ai * 2)) < 1e-6
            d.line([(x, 0), (x, 12 if big else 5)], fill=(0, 0, 255))
            if big: d.text((x + 1, 13), f'{ai:.1f}', fill=(0, 0, 255))
    for bi in np.arange(-6, 6, step):
        y = ((ab[1] + half) - bi) * PPM
        if 0 < y < im.height:
            big = abs(bi * 2 - round(bi * 2)) < 1e-6
            d.line([(0, y), (12 if big else 5, y)], fill=(0, 140, 0))
            if big: d.text((14, y - 5), f'{bi:.1f}', fill=(0, 120, 0))
    return im
ims = []
cfg = [tuple(float(x) for x in s.split(',')) for s in sys.argv[4:]]
for (a, b, half, el) in cfg:
    c = ffcam.cam(o, eu, ev, en, (a, b), half, int(2 * half * PPM), fov_deg=1.0, elev=el)
    for m in ('grey', 'flat'):
        im = ffcam.shot(lk, c, mode=m, ss=2)
        ims.append(rv.label(ruler(im, (a, b), half) if el == 0 else im, f'{m} a{a} b{b} e{el}'))
rv.grid(ims, 2).save(sys.argv[3])
