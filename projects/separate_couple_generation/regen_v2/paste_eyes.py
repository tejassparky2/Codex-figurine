"""Paste ONLY the eye region of an edited face crop back into a view.

The edited crop (from ChatGPT) is first registered to the original crop by a
scale + shift search on everything EXCEPT the eyes, so the pasted eyes sit
exactly where his eyes are; then only a feathered eye box is copied in.
Nothing outside that box changes, so the view's fit to the key is untouched.

paste_eyes.py <view.png> <crop_box x0,y0,x1,y1> <edited.png> <eye boxes in view coords: x0,y0,x1,y1;...> <out.png>
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
view_p, box_s, edit_p, eyes_s, out_p = sys.argv[1:6]
bx0, by0, bx1, by1 = [int(t) for t in box_s.split(',')]
eyes = [[int(t) for t in e.split(',')] for e in eyes_s.split(';')]
view = np.asarray(Image.open(view_p).convert('RGB')).astype(float)
orig = view[by0:by1, bx0:bx1]; W, H = bx1-bx0, by1-by0
ed = Image.open(edit_p).convert('RGB')
gray = lambda a: a.mean(2)
og = gray(orig)
emask = np.zeros((H, W), bool)
for (x0, y0, x1, y1) in eyes: emask[y0-by0-6:y1-by0+6, x0-bx0-8:x1-bx0+8] = True
use = ~emask & (og < 248)                                   # figure pixels outside the eyes
best = None
for s in np.arange(0.96, 1.041, 0.01):
    sz = int(round(W*s))
    e = np.asarray(ed.resize((sz, sz), Image.LANCZOS)).astype(float)
    for dx in range(-8, 9):
        for dy in range(-8, 9):
            x0 = (sz - W)//2 + dx; y0 = (sz - H)//2 + dy
            if x0 < 0 or y0 < 0 or x0+W > sz or y0+H > sz: continue
            c = e[y0:y0+H, x0:x0+W]
            err = np.abs(gray(c) - og)[use].mean()
            if best is None or err < best[0]: best = (err, s, dx, dy, c)
err, s, dx, dy, c = best
print('registration: scale %.2f shift (%d,%d), mean abs error outside eyes %.1f grey levels' % (s, dx, dy, err))
out = view.copy()
for (x0, y0, x1, y1) in eyes:
    m = np.zeros((H, W)); m[y0-by0-3:y1-by0+3, x0-bx0-4:x1-bx0+4] = 1.0
    m = ndi.gaussian_filter(m, 2.0)
    region = out[by0:by1, bx0:bx1]
    region[:] = region*(1-m[...,None]) + c*m[...,None]
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(out_p)
print('wrote', out_p)
