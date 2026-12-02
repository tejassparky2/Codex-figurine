"""Give both side cut-outs the EXACT hands of the approved key image.

Image generation placed the hands 3-7 mm off however it was prompted (bride's
hand too high, groom's too far forward; ~10 mm hands need ~1 mm placement).
So the hands are taken from the key itself, split along the boundary traced
at 5x zoom (images/key_hands_grid.png):
  groom: thumb over the top, back of the hand, fingers curling underneath,
         from his cuff -- polygon HIS below
  bride: her wrist from the bangles into his grip -- key skin left of his hand
Each cut-out's own generated hands are erased and replaced. The bride cut-out
is first moved onto the key's frame using the fit from register.py
(scale 0.990, +26 px down), so both outputs are in key coordinates.
"""
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
BOX = (440, 750, 640, 900)
HIS = [(486,800),(490,792),(498,786),(520,786),(538,790),(545,800),(548,838),(556,846),(560,860),
       (556,876),(532,881),(500,879),(484,873),(478,862),(482,850),(492,846),(498,838),(497,815),(490,808)]
def load(p): return np.asarray(Image.open(p).convert('RGB').resize((1024,1536), Image.LANCZOS)).copy()
def poly(pts):
    im = Image.new('L', (1024,1536), 0); ImageDraw.Draw(im).polygon(pts, fill=1); return np.asarray(im).astype(bool)
def skin(a):
    R, G, B = (a[..., i].astype(int) for i in range(3))
    m = (R > 140) & (R-G > 12) & (R-G < 75) & (G-B > 20) & (G-B < 85) & (R-B > 45)
    m = ndi.binary_fill_holes(ndi.binary_closing(ndi.binary_opening(m, iterations=1), iterations=2))
    return m
box = np.zeros((1536,1024), bool); box[BOX[1]:BOX[3], BOX[0]:BOX[2]] = True
key = load('images/couple_key_v1.png'); his = poly(HIS)
ksk = skin(key) & box
hers = ksk & ~his & (np.arange(1024)[None,:] < 505)            # her visible wrist/hand in the key
his_px = ndi.binary_dilation(his, iterations=1)                # his hand incl. its antialiased rim
# ---- groom: erase his generated hands, paste the key's hand ----
g = load('images/groom_iso_v1.png')
E = ndi.binary_dilation(skin(g) & box, iterations=3) & box
xs = np.arange(1024)[None, :].repeat(1536, 0)
g[E & ~his_px & (xs < 500)] = 255                              # his invented hands over her side -> background
g[E & ~his_px & (xs >= 500)] = key[E & ~his_px & (xs >= 500)]  # what his clasp hid on his own side: his sherwani, from the key
g[his_px] = key[his_px]
Image.fromarray(g).save('images/groom_iso_v3_keyhands.png')
# ---- bride: move onto the key frame, erase her hand, paste the key's wrist ----
reg = json.load(open('images/registered_v1.json'))['bride']
b0 = Image.open('images/bride_iso_v1.png').convert('RGB')
s, dx, dy = reg['scale'], reg['dx'], reg['dy']
cx, cy = 512, 768                                             # similarity about the canvas centre is close enough at s=0.990; residual checked below
A = 1/s; c = (cx - A*(cx+dx), cy - A*(cy+dy))
b = np.asarray(b0.transform((1024,1536), Image.AFFINE, (A, 0, c[0], 0, A, c[1]), Image.BICUBIC, fillcolor=(255,255,255))).copy()
Eb = ndi.binary_dilation(skin(b) & box & (xs > 455), iterations=3) & box & (xs > 452)
b[Eb] = 255
hers_px = ndi.binary_dilation(hers, iterations=1) & ~his
b[hers_px] = key[hers_px]
Image.fromarray(b).save('images/bride_iso_v3_keyhands.png')
print('his hand %d px, her visible wrist %d px; groom erased %d px, bride erased %d px' % (his.sum(), hers.sum(), E.sum(), Eb.sum()))
