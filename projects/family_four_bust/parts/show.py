"""show.py DIR OUT.jpg : the three parts, pulled apart along their way in, front / back / glue faces"""
import sys, numpy as np; sys.path[:0] = ['scripts', 'scripts/qa']; import quick_render as Q, review_crops as RC; from PIL import Image, ImageDraw
D, out = sys.argv[1:3]; n, h = RC.hexes(open('projects/family_four_bust/color_r1/pal.txt').read().strip()); Z = {k: np.load(f'{D}/{k}.npz') for k in ('father', 'mother', 'small')}; off = {'father': (0, 0, 0), 'mother': (18, -68, 0), 'small': (62, -95, 0)}; V, F, L, c = [], [], [], 0
for k, z in Z.items(): V.append(z['v'] + off[k]); F.append(z['f'] + c); L.append(z['l']); c += len(z['v'])
S = Q.Studio(np.concatenate(V).astype(np.float32), np.concatenate(F).astype(np.int64), np.concatenate(L).astype(int), h, n.index('gold')); T = [('from the front', S.shot(25, None, 900, 640, fast=True, elev=15)), ('from behind', S.shot(200, None, 900, 640, fast=True, elev=20))]
for k, y in (('father', 0), ('father', -40), ('mother', 180), ('mother', -50), ('small', 180), ('small', 130)): z = Z[k]; T.append((f'{k} {y}', Q.Studio(z['v'].astype(np.float32), z['f'].astype(np.int64), z['l'].astype(int), h, n.index('gold')).shot(y, None, 900, 640, fast=True, elev=8)))
o = Image.new('RGB', (1800, 640 * 4), 'white')
for i, (t, im) in enumerate(T): o.paste(im, (i % 2 * 900, i // 2 * 640)); ImageDraw.Draw(o).text((i % 2 * 900 + 10, i // 2 * 640 + 8), t, fill='red')
o.save(out, quality=90)
