"""Pixel test of the clasped hands against the key image.

In the key's hand region, skin pixels are the two hands together. A correct
pair of cut-outs puts each figure's hand skin ONLY where the key has skin, and
together they cover the key's hand skin:
  stray  = cut-out skin where the key shows NO skin (fingers into clothing,
           over bangles, into the other body)  -> should be ~0
  cover  = key hand skin covered by bride skin OR groom skin -> should be ~100%
"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
sys.path.insert(0, '../../../scripts')
from colorspace import srgb_to_lab
K, B, G = sys.argv[1:4]; OUT = sys.argv[4] if len(sys.argv) > 4 else 'images/hands_check.png'
B_DY = int(sys.argv[5]) if len(sys.argv) > 5 else 0; G_DY = int(sys.argv[6]) if len(sys.argv) > 6 else 0
BOX = (400, 700, 640, 900)                       # x0, y0, x1, y1 around the clasp in the key
def load(p):
    im = Image.open(p).convert('RGB')
    if im.size != (1024, 1536): im = im.resize((1024, 1536), Image.LANCZOS)
    return np.asarray(im)
def skin(a):
    # Skin vs gold vs white cloth, by channel gaps: skin is warm with a MODEST
    # green-blue gap (~25-75); gold has a large one (~100+); white cloth has
    # almost none. The Lab box used first missed most of the lit and shaded
    # skin in the key.
    x0, y0, x1, y1 = BOX; sub = a[y0:y1, x0:x1].astype(int)
    R, G, Bc = sub[..., 0], sub[..., 1], sub[..., 2]
    m = (R > 140) & (R - G > 12) & (R - G < 75) & (G - Bc > 20) & (G - Bc < 85) & (R - Bc > 45)
    m = ndi.binary_opening(m, iterations=1)
    return ndi.binary_fill_holes(ndi.binary_closing(m, iterations=2))
k, b, g = load(K), np.roll(load(B), B_DY, axis=0), np.roll(load(G), G_DY, axis=0)   # registration shifts from register.py
sk, sb, sg = skin(k), skin(b), skin(g)
tol = ndi.binary_dilation(sk, iterations=3)     # 3 px (~0.3 mm) of slack for edge antialiasing
px = 0.103**2
stray_b = sb & ~tol; stray_g = sg & ~tol
cover = (sk & (sb | sg)).sum() / max(sk.sum(), 1)
print('key hand skin %d px (%.1f mm2)' % (sk.sum(), sk.sum()*px))
print('bride hand skin %5d px   STRAY (not on key skin) %5d px = %.1f mm2' % (sb.sum(), stray_b.sum(), stray_b.sum()*px))
print('groom hand skin %5d px   STRAY (not on key skin) %5d px = %.1f mm2' % (sg.sum(), stray_g.sum(), stray_g.sum()*px))
print('key hand skin covered by bride or groom: %.1f%%' % (100*cover))
x0, y0, x1, y1 = BOX
vis = np.asarray(Image.fromarray(k[y0:y1, x0:x1]).convert('L').convert('RGB')).astype(float)*0.55 + 255*0.45
vis[sk] = (255, 220, 190)
vis[sb & ~sg] = (90, 140, 255); vis[sg & ~sb] = (240, 80, 80); vis[sb & sg] = (150, 60, 200)
vis[stray_b] = (0, 0, 160); vis[stray_g] = (140, 0, 0)
pan = [Image.fromarray(k[y0:y1, x0:x1]), Image.fromarray(vis.astype(np.uint8)), Image.fromarray(b[y0:y1, x0:x1]), Image.fromarray(g[y0:y1, x0:x1])]
W, H = (x1-x0)*2, (y1-y0)*2
o = Image.new('RGB', (W*4 + 30, H + 22), (255, 255, 255)); d = ImageDraw.Draw(o)
for i, (p, t) in enumerate(zip(pan, ('key', 'peach=key skin, blue=bride, red=groom, dark=STRAY', 'bride cut-out', 'groom cut-out'))):
    o.paste(p.resize((W, H), Image.LANCZOS), (i*(W+10), 22)); d.text((i*(W+10)+4, 4), t, fill=(0, 0, 0))
o.save(OUT)
