"""Horizontal cross-sections through the clasp: bride outline blue, groom red.
A section shows what a render hides -- which hand is inside which."""
import sys, numpy as np
from PIL import Image, ImageDraw
def section(v, f, z):
    t = v[f]; s = t[:,:,2] - z
    hit = (s.min(1) < 0) & (s.max(1) > 0); t, s = t[hit], s[hit]
    segs = []
    for a, b in ((0,1),(1,2),(2,0)):
        m = (s[:,a] < 0) != (s[:,b] < 0)
        w = (s[m,a] / (s[m,a] - s[m,b]))[:,None]
        segs.append((np.nonzero(m)[0], t[m,a] + w*(t[m,b]-t[m,a])))
    P = {}
    for idx, p in segs:
        for i, q in zip(idx, p): P.setdefault(i, []).append(q[:2])
    return [p for p in P.values() if len(p) == 2]
suf = sys.argv[1] if len(sys.argv) > 1 else '_s'
B = np.load('bride%s.npz' % suf); G = np.load('groom%s.npz' % suf)
Z = [float(z) for z in (sys.argv[2].split(',') if len(sys.argv) > 2 else '60,63,66,69,72,75,78'.split(','))]
X0, X1, Y0, Y1, S = 30, 75, -26, 26, 9
tiles = []
for z in Z:
    im = Image.new('RGB', (int((X1-X0)*S), int((Y1-Y0)*S)), 'white'); d = ImageDraw.Draw(im)
    for gx in range(X0, X1+1, 5): d.line([((gx-X0)*S, 0), ((gx-X0)*S, im.height)], fill=(230,230,230))
    for gy in range(Y0, Y1+1, 5): d.line([(0, (Y1-gy)*S), (im.width, (Y1-gy)*S)], fill=(230,230,230))
    for mesh, col in ((B, (30,60,220)), (G, (220,30,30))):
        for p, q in section(mesh['v'], mesh['f'], z):
            d.line([((p[0]-X0)*S, (Y1-p[1])*S), ((q[0]-X0)*S, (Y1-q[1])*S)], fill=col, width=2)
    d.text((6, 6), 'z = %.1f mm   (grid 5 mm, x %d..%d)' % (z, X0, X1), fill='black')
    tiles.append(im)
W = tiles[0].width; H = tiles[0].height; cols = 4; rows = (len(tiles)+cols-1)//cols
out = Image.new('RGB', (W*cols, H*rows), 'white')
for i, t in enumerate(tiles): out.paste(t, ((i % cols)*W, (i//cols)*H))
out.save('hands_sections%s.png' % suf); print('wrote', out.size)
