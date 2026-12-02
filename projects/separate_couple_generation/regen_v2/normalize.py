"""Put each figure's four views on one scale and one floor line for Tripo.

The views came from separate generations at slightly different sizes (bride
side views ~1272 px tall, front/back ~1378). Multi-view reconstruction wants
one object at one scale, so: crop each view to its figure, scale to a common
height, stand it on the same floor line, centre it horizontally, 1024x1536.
"""
import numpy as np
from PIL import Image
from masks import mask
from pathlib import Path
H_FIG, FLOOR = 1300, 1440
for fig in ('bride', 'groom'):
    out = Path('tripo')/fig; out.mkdir(parents=True, exist_ok=True)
    for v in ('front', 'left', 'back', 'right'):
        p = Path('input')/fig/('%s.png' % v); im = Image.open(p).convert('RGB'); m = mask(str(p))
        ys, xs = np.nonzero(m); box = (xs.min(), ys.min(), xs.max()+1, ys.max()+1)
        crop = im.crop(box); s = H_FIG/crop.height
        crop = crop.resize((round(crop.width*s), H_FIG), Image.LANCZOS)
        canvas = Image.new('RGB', (1024, 1536), (255, 255, 255))
        canvas.paste(crop, ((1024 - crop.width)//2, FLOOR - H_FIG))
        canvas.save(out/('%s.png' % v))
        print('%s %-5s scale %.3f -> %dx%d' % (fig, v, s, crop.width, crop.height))
