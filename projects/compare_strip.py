"""Texture strip (top) vs filament labels (bottom), same 4 views; optional crops for zoom checks.
python compare_strip.py labels.npy color.json out.png [--crops "az,cx,cz,w;..."]"""
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '../../'); from zoomview import raster
labf, colf, out = sys.argv[1:4]; crops = sys.argv[5] if len(sys.argv) > 5 else ''
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; tex = d['c'].astype(float)[f].mean(1)
pal = json.load(open(colf))['palette']; rgb = np.array([[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in pal], float)
fc = rgb[np.load(labf)]
views = [tuple(map(float, c.split(','))) for c in crops.split(';')] if crops else [(0, 0, 75, 160), (270, 0, 75, 160), (180, 0, 75, 160), (90, 0, 75, 160)]
PX = 700 if crops else 620; font = ImageFont.truetype('arialbd.ttf', 22)
cols = []
for az, cx, cz, w in views:
    a, _ = raster(v, f, tex, az, 0, cx, cz, w, PX); b, _ = raster(v, f, fc, az, 0, cx, cz, w, PX)
    A = Image.fromarray(a); B = Image.fromarray(b)
    ImageDraw.Draw(A).text((8, 6), 'TRIPO TEXTURE', fill='black', font=font); ImageDraw.Draw(B).text((8, 6), 'FILAMENTS', fill='black', font=font)
    c = Image.new('RGB', (PX, 2 * PX + 6), 'white'); c.paste(A, (0, 0)); c.paste(B, (0, PX + 6)); cols.append(c)
s = Image.new('RGB', (len(cols) * (PX + 6), 2 * PX + 6), 'white')
for i, c in enumerate(cols): s.paste(c, (i * (PX + 6), 0))
s.save(out); print('wrote', out, s.size)
