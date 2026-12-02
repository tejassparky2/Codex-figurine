"""Show art | filament label map for a view (crops), using pixar_paint's classify + label_image."""
import sys, json, numpy as np
from PIL import Image
views, fname, out = sys.argv[1], sys.argv[2], sys.argv[3]; crops = sys.argv[4] if len(sys.argv) > 4 else ''
src = open(__file__.replace('artlab_check.py', 'pixar_paint.py')).read()
argv = sys.argv; sys.argv = ['x', views]; exec(src[:src.index('# ---- A:')]); exec(src[src.index('def label_image'):src.index('VIEWS =')])
lab, bb = label_image(f'{views}/{fname}')
rgb = np.array([[int(h[i:i+2],16) for i in (1,3,5)] for h in pal]+[[235,235,238]],np.uint8)
im = rgb[np.where(lab<0,len(pal),lab)]; art = np.asarray(Image.open(f'{views}/{fname}').convert('RGB'))
tiles = []
for c in (crops.split(';') if crops else ['0,%d,0,%d' % art.shape[:2]]):
    y0, y1, x0, x1 = map(int, c.split(','))
    t = np.concatenate([art[y0:y1, x0:x1], np.full((y1-y0, 6, 3), 255, np.uint8), im[y0:y1, x0:x1]], 1)
    sc = max(1, int(560 / (y1 - y0)))
    tiles.append(Image.fromarray(t).resize((t.shape[1]*sc, t.shape[0]*sc), Image.NEAREST))
W_ = max(t.width for t in tiles); H_ = sum(t.height + 6 for t in tiles)
sheet = Image.new('RGB', (W_, H_), 'white'); y = 0
for t in tiles: sheet.paste(t, (0, y)); y += t.height + 6
sheet.save(out); print('wrote', out, sheet.size)
