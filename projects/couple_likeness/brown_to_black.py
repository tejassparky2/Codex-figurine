"""Recolour the dark-brown filament areas (hair, beard, brows, lash lines) to black,
keeping the shading so the form still reads. usage: brown_to_black.py in.png out.png"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, '../../scripts'); from colorspace import srgb_to_lab
src, dst = sys.argv[1], sys.argv[2]
im = np.asarray(Image.open(src).convert('RGB')).astype(float); H, W, _ = im.shape
lab = srgb_to_lab(im.reshape(-1, 3)).reshape(H, W, 3); L, a, b = lab[...,0], lab[...,1], lab[...,2]
hue = np.degrees(np.arctan2(b, a)); chroma = np.hypot(a, b)
# dark brown: dark, warm hue, some chroma; red lips/turban are excluded by a* and hue
brown = (L < 48) & (chroma > 6) & (chroma < 40) & (hue > 25) & (hue < 85) & (a < 28)
brown = ndimage.binary_opening(brown, iterations=1) | (brown & ndimage.binary_dilation(ndimage.binary_opening(brown, iterations=1), iterations=2))
# soft edge weight for anti-aliased borders
w = ndimage.gaussian_filter(brown.astype(float), 0.8); w = np.clip(w*1.6, 0, 1)
ref = np.percentile(L[brown], 80) if brown.any() else 40
shade = np.clip(L/ref, 0.25, 1.35)
black = np.stack([14 + 34*shade]*3, -1)            # Numakers black #0E0E10 lifted by the lighting, neutral
out = im*(1 - w[...,None]) + black*w[...,None]
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(dst)
print(dst, 'recoloured %.1f%% of pixels' % (100*brown.mean()))
