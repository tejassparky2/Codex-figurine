import sys, numpy as np; sys.path[:0] = ['scripts', 'scripts/qa']; import quick_render as Q, review_crops as RC; from PIL import Image
J = 'projects/family_four_bust/'; n, h = RC.hexes(open(J + 'color_r1/pal.txt').read().strip()); T = []
for f in sys.argv[2:]:
    z = np.load(f); S = Q.Studio(z['v'].astype(np.float32), z['f'].astype(np.int64), z['l'].astype(int), h, 6)
    T.append([S.shot(0, [a, a + 15, c - 2, c + 6, e - 2.3, e + 2.3], 1250, 383, elev=4, margin=.0) for a, c, e in ((61.3, -24, 65.4), (17, -22, 92.3), (-22.5, -9, 105.6), (-66.5, -28, 98.4))])
W = Image.new('RGB', (1250 * len(T), 383 * 4)); [W.paste(i, (1250 * a, 383 * b)) for a, c in enumerate(T) for b, i in enumerate(c)]; W.save(sys.argv[1], quality=92)
