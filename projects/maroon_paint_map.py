"""Picture of what the U1 prints (before painting, with the 2 pauses) and what to paint, from the final labels.
Run inside <job>/print_maroon*:  python ../../maroon_paint_map.py out.png"""
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '../../'); from zoomview import raster
import os
d = np.load(os.environ.get('MESH', 'bust_r.npz')); v, f = d['v'], d['f']; lab = np.load('labels_true_final.npy'); slot = np.load('labels_print.npy')
info = json.load(open('output/print_plan.json')); Z1, Z2 = info['pause_1_mm'], info['pause_2_mm']
true = np.array([(241,236,225),(14,14,16),(187,30,16),(110,11,5),(222,164,133),(255,204,51)], float)
W, K, R, M, S, G = range(6)
printed = true[lab].copy(); printed[(slot == 0) & (lab == G)] = true[W]; printed[(slot == 0) & (lab == R)] = true[W]
paint = true[lab] * 0.22 + 255 * 0.78
paint[(slot == 0) & (lab == G)] = (255, 190, 0); paint[(slot == 0) & (lab == R)] = (225, 0, 40)
PX, WMM, CZ = 560, 165, 76; font = ImageFont.truetype('arialbd.ttf', 21); sm = ImageFont.truetype('arial.ttf', 17)
def panel(fc, az, title, lines):
    im = Image.fromarray(raster(v, f, fc, az, 0, 0, CZ, WMM, PX)[0]); dr = ImageDraw.Draw(im)
    if lines:
        for zz, t in ((Z1, 'PAUSE 1  %.1f mm  T4: gold -> skin' % Z1), (Z2, 'PAUSE 2  %.1f mm  T2: red -> black' % Z2)):
            y = PX / 2 - (zz - CZ) * PX / WMM; dr.line([(0, y), (PX, y)], fill=(0, 90, 255), width=3); dr.text((6, y - 21), t, fill=(0, 60, 200), font=sm)
    dr.text((8, 6), title, fill='black', font=font); return im
views = ((0, 'front'), (270, 'bride side'), (180, 'back'), (90, 'groom side'))
rows = [[panel(printed, a, 'PRINTS (%s)' % t, True) for a, t in views], [panel(paint, a, 'PAINT (%s)' % t, False) for a, t in views]]
H = 2 * PX + 10 + 150; sheet = Image.new('RGB', (4 * PX + 30, H), 'white')
for r, row in enumerate(rows):
    for c, im in enumerate(row): sheet.paste(im, (c * (PX + 10), r * (PX + 10)))
dr = ImageDraw.Draw(sheet); y0 = 2 * PX + 22
dr.text((10, y0), 'U1 toolheads:  T1 Pure White  |  T2 Nuclear Red, swap to Black at %.1f mm  |  T3 Imperial Red  |  T4 Bahama Yellow, swap to Apricot at %.1f mm' % (Z2, Z1), fill='black', font=font)
dr.rectangle([10, y0 + 40, 32, y0 + 62], fill=(255, 190, 0), outline='black'); dr.text((40, y0 + 40), 'paint GOLD (prints white): %.0f cm2  -  all gold above %.1f mm' % (info['paint_gold_mm2'] / 100, Z1), fill='black', font=sm)
dr.rectangle([10, y0 + 72, 32, y0 + 94], fill=(225, 0, 40), outline='black'); dr.text((40, y0 + 72), 'paint RED (prints white): %.0f cm2  -  lips, bindi, tilak, red flowers above %.1f mm' % (info['paint_red_mm2'] / 100, Z2), fill='black', font=sm)
sheet.save(sys.argv[1]); print('wrote', sys.argv[1], sheet.size)
