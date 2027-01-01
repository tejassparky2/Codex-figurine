"""pic3.py DIR OUT.jpg : what goes together, for the owner: three parts apart (front, back) and glued"""
import sys, numpy as np; sys.path[:0] = ['scripts', 'scripts/qa']; import quick_render as Q, review_crops as RC; from PIL import Image, ImageDraw, ImageFont
D, out = sys.argv[1:3]; n, h = RC.hexes(open('projects/family_four_bust/color_r1/pal.txt').read().strip()); K = ('father', 'mother', 'small'); Z = {k: np.load(f'{D}/{k}.npz') for k in K}; f = lambda s: ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', s)
def st(off): V, F, L, c = [], [], [], 0; [(V.append(z['v'] + o), F.append(z['f'] + s), L.append(z['l'])) for z, o, s in zip(Z.values(), off, np.cumsum([0] + [len(z['v']) for z in Z.values()]))]; return Q.Studio(np.concatenate(V).astype(np.float32), np.concatenate(F).astype(np.int64), np.concatenate(L).astype(int), h, 6)
ap = st([(0, 0, 0), (62, 0, 0), (112, 0, 0)]); gl = st([(0, 0, 0)] * 3); W = Image.new('RGB', (1500, 2560), 'white'); d = ImageDraw.Draw(W); y = 0
for t, s, yaw, names in (('3 parts, from the front', ap, 0, (('1', .24), ('2', .58), ('3', .86))), ('3 parts, from behind (flat glue faces)', ap, 180, (('3', .14), ('2', .42), ('1', .76))), ('Glued together', gl, 0, ())):
    im = s.shot(yaw, None, 1500, 1100, fast=True); a = np.asarray(im.convert('L')) < 200; r = np.where(a.any(1))[0]; im = im.crop((0, max(r[0] - 20, 0), 1500, min(r[-1] + 20, 1100))); d.text((30, y + 8), t, font=f(44), fill=(20, 20, 20)); W.paste(im, (0, y + 72))
    for m, x in names: X = int(1500 * x); d.ellipse((X - 34, y + 84, X + 34, y + 152), fill=(200, 30, 30)); d.text((X - 13, y + 88), m, font=f(44), fill='white')
    y += im.height + 90
W.crop((0, 0, 1500, y)).save(out, quality=92); print(y)
