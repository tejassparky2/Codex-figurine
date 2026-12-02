"""Repaint a preview image in the six real spool colours only.
Every figurine pixel is assigned to its nearest spool (by colour, with lightness
down-weighted so shadows keep their hue), labels are cleaned with a mode filter,
and the pixel is repainted as that spool colour times the original shading, so
the result shows exactly what the printer can lay down, lit the same way.
usage: filament_preview.py in.png out.png"""
import sys, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
sys.path.insert(0, '../../scripts'); from colorspace import srgb_to_lab
PAL = {'red': '#B5212B', 'white': '#F4F2ED', 'gold': '#D4A72C', 'blue': '#1E3A9E', 'skin': '#E8A87C', 'dark': '#3B281D'}
names = list(PAL); P = np.array([[int(h[i:i+2], 16) for i in (1,3,5)] for h in PAL.values()], float)
src, dst = sys.argv[1], sys.argv[2]
im = np.asarray(Image.open(src).convert('RGB')).astype(float); H, W, _ = im.shape
lab = srgb_to_lab(im.reshape(-1,3)).reshape(H, W, 3)
# background: low-chroma light pixels connected to the border
chroma = np.hypot(lab[...,1], lab[...,2])
bgc = (chroma < 8) & (lab[...,0] > 70)
lbl, n = ndimage.label(bgc); border = np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:,0], lbl[:,-1]]))
bg = np.isin(lbl, border[border > 0])
bg = ndimage.binary_opening(bg, iterations=2)
plab = srgb_to_lab(P)
w = np.array([0.45, 1, 1])
d = (((lab[...,None,:] - plab[None,None])*w)**2).sum(-1)
lab_i = d.argmin(-1)
# shaded white plastic reads beige and lands on skin; real skin carries clearly more colour
SK, WH = names.index('skin'), names.index('white')
lab_i[(lab_i == SK) & (chroma < 22)] = WH                         # jasmine shadow, blouse shading: clearly not skin
pale = (lab_i == SK) & (chroma < 42) & (lab[...,0] > 72)            # pearls OR skin highlights: same colour range
thin = pale & ~ndimage.binary_opening(pale, structure=np.ones((5, 5), bool))
# a pearl strand hangs from the white pearl band; a highlight edge is surrounded by skin
other_white = (lab_i == WH)
cc, n = ndimage.label(thin)
for c_ in range(1, n+1):
    m = cc == c_
    if (ndimage.binary_dilation(m, iterations=2) & other_white).any(): lab_i[m] = WH
# mode filter on labels (7x7), foreground only
onehot = np.stack([(lab_i == k).astype(float) for k in range(len(names))], -1)
sm = np.stack([ndimage.uniform_filter(onehot[...,k], 5) for k in range(len(names))], -1)
lab_i = sm.argmax(-1)
# fold small islands (ear-shadow red, skin flecks between jasmine flowers) into their surroundings
for it in range(2):
    for k in range(len(names)):
        cc, n = ndimage.label((lab_i == k) & ~bg)
        if n == 0: continue
        sizes = ndimage.sum(np.ones_like(cc), cc, range(1, n+1))
        for c_ in np.nonzero(sizes < 260)[0] + 1:
            m = cc == c_; ring = ndimage.binary_dilation(m, iterations=2) & ~m & ~bg
            if ring.any():
                vals = np.bincount(lab_i[ring], minlength=len(names)); vals[k] = 0; lab_i[m] = vals.argmax()
# shading: original lightness relative to that spool's typical lightness in this image
L = lab[...,0]; out = np.zeros_like(im)
for k in range(len(names)):
    m = (lab_i == k) & ~bg
    if not m.any(): continue
    ref = np.percentile(L[m], 75)
    shade = np.clip(L/ max(ref, 1), 0.45, 1.12)
    out[m] = np.clip(P[k][None]*shade[m][:,None], 0, 255)
out[bg] = im[bg]
Image.fromarray(out.astype(np.uint8)).save(dst)
fg = ~bg; print(dst, {names[k]: round(100*((lab_i == k) & fg).sum()/fg.sum(), 1) for k in range(len(names))})
