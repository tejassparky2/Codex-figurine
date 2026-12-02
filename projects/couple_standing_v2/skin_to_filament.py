"""Recolour the skin in a ChatGPT preview to the REAL Apricot print colour, keeping its shading.

ChatGPT paints skin warm tan/orange; the Apricot spool prints pale peach-beige (~#E2C4A6 in
studio light, measured from the user's own prints -- see memory filament-stock). Asking ChatGPT
to fix it redraws the faces, so this shifts only skin pixels in Lab:
    a*, b* -> target chroma (+ a damped copy of the local variation), L -> shifted to the target mean.
Usage: python skin_to_filament.py in.png out.png [--target #E2C4A6] [--mask mask.png]
"""
import sys, argparse
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, '../../scripts')
import colorspace

def lab_to_srgb(lab):
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    fy = (L + 16) / 116; fx = fy + a / 500; fz = fy - b / 200
    d = 6 / 29
    finv = lambda t: np.where(t > d, t ** 3, 3 * d * d * (t - 4 / 29))
    X, Y, Z = 0.95047 * finv(fx), 1.0 * finv(fy), 1.08883 * finv(fz)
    M = np.array([[3.2404542, -1.5371385, -0.4985314], [-0.9692660, 1.8760108, 0.0415560], [0.0556434, -0.2040259, 1.0572252]])
    lin = np.stack([X, Y, Z], -1) @ M.T
    lin = np.clip(lin, 0, 1)
    srgb = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.clip(srgb * 255 + 0.5, 0, 255).astype(np.uint8)

ap = argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out')
ap.add_argument('--target', default='#DEA485')   # measured from the user's printed Apricot (4 photos, 2026-11-17)
ap.add_argument('--mask')
a = ap.parse_args()
im = np.asarray(Image.open(a.inp).convert('RGB'))
lab = colorspace.srgb_to_lab(im.reshape(-1, 3).astype(float)).reshape(im.shape)
L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
C = np.hypot(A, B); H = np.degrees(np.arctan2(B, A)) % 360
# skin: warm hue, moderate chroma, mid/high lightness. Excludes gold (high chroma, hue ~80+),
# red cloth/lips (hue < 35 or very high a*), white (low chroma), black hair.
skin = (H > 36) & (H < 68) & (C > 12) & (C < 66) & (L > 30) & (L < 92) & (A < 42) & (B < 56)   # gold jewellery: hue 72-90, b* 55-80
from scipy import ndimage
skin = (H > 36) & (H < 68) & (C > 12) & (C < 66) & (L > 30) & (L < 92) & (A < 42) & (B < 56)   # gold jewellery: hue 72-90, b* 55-80
lbl, n = ndimage.label(skin); sizes = ndimage.sum(skin, lbl, range(1, n + 1))
keep = np.isin(lbl, 1 + np.nonzero(sizes >= 0.0004 * skin.size)[0])        # faces, necks, arms, hands only
meanC = ndimage.mean(C, lbl, range(1, n + 1))
keep &= np.isin(lbl, 1 + np.nonzero(meanC >= 24)[0])   # cream cloth shading has C ~15-20; skin ~30-40
keep = ndimage.binary_fill_holes(ndimage.binary_closing(keep, iterations=3)) & (skin | ndimage.binary_dilation(skin, iterations=2))
m = Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
w = np.asarray(m).astype(float) / 255.0
t = colorspace.srgb_to_lab(np.array([[int(a.target[i:i + 2], 16) for i in (1, 3, 5)]], float))[0]
sel = w > 0.5
Lm, Am, Bm = L[sel].mean(), A[sel].mean(), B[sel].mean()
print('skin pixels %.1f%%; was Lab %.1f %.1f %.1f -> target %.1f %.1f %.1f' % (100 * sel.mean(), Lm, Am, Bm, *t))
new = np.stack([np.clip(L - Lm + t[0], 0, 100), t[1] + 0.4 * (A - Am), t[2] + 0.4 * (B - Bm)], -1)
out = lab_to_srgb(new)
res = (im * (1 - w[..., None]) + out * w[..., None]).astype(np.uint8)
Image.fromarray(res).save(a.out)
if a.mask: Image.fromarray((w * 255).astype(np.uint8)).save(a.mask)
