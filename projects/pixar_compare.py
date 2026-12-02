"""Measure and show how well the painted model matches each approved art view (1:1 check).
Run inside <job>/print_pixar:  python ../../pixar_compare.py ../pixar/views out_dir
For each view: art (as filament labels) | model rendered from that view in the art's own pixel frame |
mismatch overlay (magenta = differs), and a per-zone mismatch table (head / upper body / lower body).
Registration reuses pixar_paint.register (silhouette fit + search against the model's own labels).
"""
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
views_dir, out_dir = sys.argv[1], sys.argv[2]; os.makedirs(out_dir, exist_ok=True)
# reuse pixar_paint's geometry + register() without running its paint step
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pixar_paint.py')).read()
head = src[:src.index('final = A_lab.copy()')]
sys.argv = ['x', views_dir]; exec(head)
lab = np.load('labels.npy')
rgb = np.array([[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in pal] + [[235, 235, 238]], np.uint8)
font = ImageFont.truetype('arialbd.ttf', 22)
rows = []
for fname in ('front.png', 'faces_right.png', 'back.png', 'faces_left.png'):
    ax, sgn, dax, dsg = VIEWS[fname]
    art, (x0, x1, y0, y1) = label_image(f'{views_dir}/{fname}'); Hh, Ww = art.shape
    lv, good, cosw, best = register(fname, lab)
    s, du, dz = best[1:]
    Uc = sgn * cen[:, ax]; Zc = cen[:, 2]; Dc = dsg * cen[:, dax]
    px = x0 + ((x1 - x0) - s * (Uc.max() - Uc.min())) / 2 + (Uc - Uc.min() + du) * s
    py = y1 - (Zc - Zc.min() + dz) * s
    model = np.full((Hh, Ww), -1); depth = np.full((Hh, Ww), -np.inf)
    sel = np.nonzero(good)[0]                            # only faces this camera actually sees (z-buffer)
    o = sel[np.argsort(Dc[sel])]                         # far first, near overwrites
    xi = np.clip(px[o].astype(int), 0, Ww - 1); yi = np.clip(py[o].astype(int), 0, Hh - 1)
    model[yi, xi] = lab[o]
    filled = model >= 0
    if (~filled).any():                                   # close pinholes between face samples
        idx = ndimage.distance_transform_edt(~filled, return_distances=False, return_indices=True)
        near = model[idx[0], idx[1]]; dist = ndimage.distance_transform_edt(~filled)
        model = np.where(dist <= 2, near, model)
    both = (art >= 0) & (model >= 0); diff = both & (art != model)
    zones = {'head': (0, 0.42), 'upper body': (0.42, 0.7), 'lower body': (0.7, 1.0)}
    zrow = {}
    for zn, (za, zb) in zones.items():
        ya, yb = int(y0 + za * (y1 - y0)), int(y0 + zb * (y1 - y0)); m = np.zeros_like(both); m[ya:yb] = True
        zrow[zn] = 100 * (diff & m).sum() / max((both & m).sum(), 1)
    tot = 100 * diff.sum() / max(both.sum(), 1)
    rows.append((fname, tot, zrow))
    A = rgb[np.where(art < 0, len(pal), art)]; M = rgb[np.where(model < 0, len(pal), model)]
    O = M.copy(); O[diff] = [255, 0, 255]
    tile = np.concatenate([A, np.full((Hh, 12, 3), 255, np.uint8), M, np.full((Hh, 12, 3), 255, np.uint8), O], 1)
    im = Image.fromarray(tile); dr = ImageDraw.Draw(im)
    dr.text((10, 8), 'ART  %s' % fname, fill='black', font=font); dr.text((Ww + 22, 8), 'MODEL (painted)', fill='black', font=font)
    dr.text((2 * Ww + 34, 8), 'MISMATCH %.1f%%' % tot, fill='black', font=font)
    im.save(os.path.join(out_dir, 'compare_' + fname))
    print('%-16s mismatch %5.1f%%   head %5.1f%%  upper %5.1f%%  lower %5.1f%%   (scale %.2f px/mm, shift %+.1f/%+.1f mm)' % (
        fname, tot, zrow['head'], zrow['upper body'], zrow['lower body'], s, du, dz), flush=True)
json.dump([{'view': r[0], 'mismatch_pct': round(r[1], 2), 'zones': {k: round(v_, 2) for k, v_ in r[2].items()}} for r in rows],
          open(os.path.join(out_dir, 'compare.json'), 'w'), indent=2)
