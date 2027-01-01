"""face_pics.py DIR : whole-head close-ups of the four faces from the FINAL glued parts, each beside the approved picture at the SAME scale, then the heads turned to both sides"""
import re, sys, numpy as np; sys.path[:0] = ['scripts', 'scripts/qa']; import quick_render as Q, review_crops as RC; from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; J = 'projects/family_four_bust/'; R = J + 'renders/r1/'; n, h = RC.hexes(open(J + 'color_r1/pal.txt').read().strip()); V, F, L, c = [], [], [], 0; f = lambda s: ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', s)
for k in ('father', 'mother', 'small'): z = np.load(f'{D}/{k}.npz'); V.append(z['v']); F.append(z['f'] + c); L.append(z['l']); c += len(z['v'])
V = np.concatenate(V).astype(np.float32); F = np.concatenate(F).astype(np.int64); L = np.concatenate(L).astype(int); C = V[F].mean(1)
import json; at = dict(re.findall(r'--at=(\w+):([-\d.,]+)', open(J + 'color_r1/dot/at.txt').read())); M = dict(b1R=(428, 413, 288), b1L=(439, 413, 287), dR=(416, 419, 296), dL=(426, 416, 296), mR=(431, 435, 281), mL=(442, 442, 281), b2R=(424, 424, 281), b2L=(435, 429, 281)); EYE = {}
for k, (x, y, r) in M.items(): a = [float(v) for v in at[k].split(',')]; EYE[k] = (a[0] + (x - 500) * .004, a[2] - 1 - (y - 500) * .004); L[(L == 1) & (np.hypot(C[:, 0] - EYE[k][0], C[:, 2] - EYE[k][1]) < r * .004 + .06) & (C[:, 1] < a[1] + 12)] = len(h)      # irises drawn as black as they print: the studio light makes them grey
h = list(h) + ['#000000']; S = Q.Studio(V, F, L, h, 6); _s = S.shot
def dark(*a, **k):                                         # the same picture with the irises at the printed black
    im = np.asarray(_s(*a, **k).convert('RGB')).astype(float); b = np.asarray(_s(*a, **k, flat=True))[..., 0] == len(h); from scipy.ndimage import gaussian_filter as gf; w = gf(b.astype(float), .8)[..., None]; return Image.fromarray((im * (1 - w) + im * .3 * w).clip(0, 255).astype(np.uint8))
S.shot = dark
A = Image.open(J + 'art/front_2.png').convert('RGB'); K = A.size[0] / 1000; lo, hi = V.min(0), V.max(0); sc = (911 - 93) / (hi[0] - lo[0]); ax = lambda x: (93 + (x - lo[0]) * sc) * K; az = lambda z: (636 - z * sc) * K
P = [('Older boy', -60, 97), ('Father', -16, 106), ('Mother', 25, 88), ('Small boy', 69, 63)]; W = 1100; HALF = {'Older boy': 23, 'Father': 24, 'Mother': 27, 'Small boy': 20}
def shot(x, z, q, y): t = (q / 1400., None); v = np.array([x, -18, z], np.float32) - S.c; a = np.radians(y); r = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); return S.shot(y, None, W, W, elev=0, lock=(q / 1400., (r @ v)))
DX = {'Older boy': 0, 'Father': 0, 'Mother': 0, 'Small boy': 0}; DY = {'Older boy': 3, 'Father': 2, 'Mother': 4, 'Small boy': 7}
m = Image.new('RGB', (2 * W, 4 * (W + 60)), 'white'); s = Image.new('RGB', (2 * W, 4 * (W + 60)), 'white'); dm, ds = ImageDraw.Draw(m), ImageDraw.Draw(s)
for i, (t, x, z) in enumerate(P):
    q = HALF[t]; y0 = i * (W + 60); a = A.crop([int(ax(x - q)), int(az(z + q)), int(ax(x + q)), int(az(z - q))]).resize((W, W), 3); m.paste(a, (0, y0 + 60)); m.paste(shot(x, z, q, 0), (W, y0 + 60)); dm.text((20, y0 + 6), t + ': approved picture', font=f(38), fill=(20, 20, 20)); dm.text((W + 20, y0 + 6), t + ': our 3D model', font=f(38), fill=(20, 20, 20))
    for j, (y, w) in enumerate(((32, 'turned left'), (-32, 'turned right'))): s.paste(shot(x, z, q, y), (j * W, y0 + 60)); ds.text((j * W + 20, y0 + 6), f'{t}, {w}', font=f(38), fill=(20, 20, 20))
E = Image.new('RGB', (2200, 4 * 470), 'white'); de = ImageDraw.Draw(E)
for i, (t, a, b) in enumerate((('Older boy', 'b1R', 'b1L'), ('Father', 'dR', 'dL'), ('Mother', 'mR', 'mL'), ('Small boy', 'b2R', 'b2L'))):
    x, z = (np.array(EYE[a]) + EYE[b]) / 2; q = 9.6; g = S.shot(0, None, 1100, 1100, elev=0, lock=(q / 1400., np.array([x, -18, z], np.float32) - S.c)).crop((0, 350, 1100, 770)); ya = az(z) - DY[t] * K; k2 = A.crop([int(ax(x + DX[t] - q)), int(ya - q * sc * K * 420 / 1100), int(ax(x + DX[t] + q)), int(ya + q * sc * K * 420 / 1100)]).resize((1100, 420), 3)
    E.paste(k2, (0, i * 470 + 50)); E.paste(g, (1100, i * 470 + 50)); de.text((16, i * 470 + 4), t + ': approved picture', font=f(32), fill=(20, 20, 20)); de.text((1116, i * 470 + 4), t + ': our 3D model', font=f(32), fill=(20, 20, 20))
E.save(R + 'Eyes-picture-and-model.jpg', quality=93)
m.save(R + 'Faces-picture-and-model.jpg', quality=92); s.save(R + 'Faces-turned.jpg', quality=92); print(m.size)
