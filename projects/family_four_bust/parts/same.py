"""same.py DIR OUT.jpg : the glued family beside the one-piece model, same camera; every pixel whose colour differs is marked"""
import sys, numpy as np; sys.path[:0] = ['scripts', 'scripts/qa']; import quick_render as Q, review_crops as RC; from PIL import Image, ImageDraw; from scipy import ndimage as ndi
D, out = sys.argv[1:3]; n, h = RC.hexes(open('projects/family_four_bust/color_r1/pal.txt').read().strip()); V, F, L, c = [], [], [], 0
for k in ('father', 'mother', 'small'): z = np.load(f'{D}/{k}.npz'); V.append(z['v']); F.append(z['f'] + c); L.append(z['l']); c += len(z['v'])
A = Q.Studio(np.concatenate(V).astype(np.float32), np.concatenate(F).astype(np.int64), np.concatenate(L).astype(int), h, 6); z = np.load('projects/family_four_bust/color_r1/work/f8.npz'); v = z['v'].copy(); v[:, 2] = np.maximum(v[:, 2] - 1, 0); B = Q.Studio(v.astype(np.float32), z['f'].astype(np.int64), z['l'].astype(int), h, 6); T = []; px = (1100, 760)
for y, e in ((0, 0), (-35, 5), (35, 5), (180, 10), (150, 10), (-150, 10), (-90, 5)):
    a, b = (S.shot(y, None, *px, fast=True, elev=e) for S in (A, B)); d = np.abs(np.asarray(a).astype(int) - np.asarray(b).astype(int)).max(2) > 45; lab, m = ndi.label(ndi.binary_dilation(d, iterations=2)); sz = ndi.sum(d, lab, range(1, m + 1)); o = a.copy(); dr = ImageDraw.Draw(o); big = 0
    for s, sl in zip(sz, ndi.find_objects(lab)):
        if s > 25: big += 1; dr.ellipse((sl[1].start - 8, sl[0].start - 8, sl[1].stop + 8, sl[0].stop + 8), outline=(255, 0, 255), width=2)
    dr.text((8, 6), f'yaw {y}: {d.sum()} px differ, {big} spots', fill='red'); T.append(o); print(y, int(d.sum()), 'px', big, 'spots')
o = Image.new('RGB', (2200, 760 * 4), 'white')
for i, t in enumerate(T): o.paste(t, (i % 2 * 1100, i // 2 * 760))
o.save(out, quality=90)
