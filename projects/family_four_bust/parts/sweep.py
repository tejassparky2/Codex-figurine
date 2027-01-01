"""sweep.py NAMES OUTPREFIX [cut] : the glued family (or one part) from 24 directions, every picture cut into big tiles: nothing is looked at smaller than about 25 px per mm"""
import sys, numpy as np; sys.path[:0] = ['scripts', 'scripts/qa']; import quick_render as Q, review_crops as RC; from PIL import Image, ImageDraw, ImageFont
J = 'projects/family_four_bust/'; D = sys.argv[3] if len(sys.argv) > 3 else 'parts/e9'; n, h = RC.hexes(open(J + 'color_r1/pal.txt').read().strip()); V, F, L, c = [], [], [], 0
for k in sys.argv[1].split(','): z = np.load(J + f'{D}/{k}.npz'); V.append(z['v']); F.append(z['f'] + c); L.append(z['l']); c += len(z['v'])
V = np.concatenate(V).astype(np.float32); S = Q.Studio(V, np.concatenate(F).astype(np.int64), np.concatenate(L).astype(int), h, 6); f = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 34)
i = 0
for el in (0, 40, -30):
    for y in range(0, 360, 45):
        a = S.shot(y, None, 3600, 2500, elev=el, margin=.01); ImageDraw.Draw(a).text((20, 20), f'yaw {y} elev {el}', font=f, fill=(200, 0, 0)); a.save(f'{sys.argv[2]}_{el:+d}_{y:03d}.jpg', quality=88); i += 1
print(i, 'pictures')
