import sys, numpy as np; sys.path[:0] = ['scripts', 'scripts/qa']; import quick_render as Q, review_crops as RC; from PIL import Image, ImageDraw
J = 'projects/family_four_bust/'; n, h = RC.hexes(open(J + 'color_r1/pal.txt').read().strip()); z = np.load(sys.argv[1]); S = Q.Studio(z['v'].astype(np.float32), z['f'].astype(np.int64), z['l'].astype(int), h, 6); T = []
for name, c in (('mother R', (20.6, -20.5, 91)), ('mother L', (27.9, -19.7, 91.5)), ('older R', (-63.6, -27, 97.2)), ('older L', (-55.6, -25.3, 98)), ('small R', (65.7, -22.6, 64.8)), ('small L', (72.0, -22.9, 65.2)), ('father R', (-19.5, -8.3, 105.3)), ('father L', (-10.6, -6.4, 105.2))):
    for y in (-60, 0, 60):
        b = [c[0] - 2, c[0] + 2, c[1] - 2, c[1] + 2, c[2] - 1.6, c[2] + 1.6]; im = S.shot(y, b, 720, 560, elev=8, margin=.0); ImageDraw.Draw(im).text((8, 8), f'{name} {y}', fill=(200, 0, 0)); T.append(im)
W = Image.new('RGB', (720 * 6, 560 * 4)); [W.paste(t, (k % 6 * 720, k // 6 * 560)) for k, t in enumerate(T)]; W.resize((2592, 1344), 3).save(sys.argv[2], quality=92)
