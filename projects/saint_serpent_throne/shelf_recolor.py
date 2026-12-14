"""Show an art image in the shelf filament colours only (owner 2026-12-14 "Only show in colors we have").
Pixels are classed by Lab rules (hue, chroma, b/L - robe shadow and skin have the same chroma but differ in b/L),
the class map is mode-filtered, then each class takes its spool hex (pipeline/rules.py SHELF / PREVIEW_HEX), keeping
the pixel's lightness offset from its class mean so the shading stays.  usage: shelf_recolor.py IN.png OUT.png"""
import sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
from skimage.color import rgb2lab, lab2rgb
sys.path.insert(0, "pipeline")
from rules import SHELF, PREVIEW_HEX
hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0
SPOOL = {1: PREVIEW_HEX["Apricot"], 2: SHELF["Orange"], 3: SHELF["Silk Gold"], 4: SHELF["Simply Silver"], 5: SHELF["Tan"],
         6: SHELF["Pure White"], 7: SHELF["Black"], 8: SHELF["Red"]}
NAMES = {1: "skin Apricot", 2: "Orange", 3: "Silk Gold", 4: "Simply Silver", 5: "Tan", 6: "Pure White", 7: "Black", 8: "Red"}
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")) / 255.0
lab = rgb2lab(im); L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
C = np.hypot(a, b); hue = np.degrees(np.arctan2(b, a)); bl = b / np.maximum(L, 1)
bright = (L > 93) & (C < 6)
lbl, _ = ndimage.label(bright); edge = np.unique(np.r_[lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]); bg = np.isin(lbl, edge[edge > 0])
cls = np.full(L.shape, 4, np.uint8)                                   # default: snake grey
cls[(C >= 22) & (hue > 38) & (hue <= 75) & (bl <= 0.76)] = 1          # skin
cls[(C >= 40) & (hue > 45) & (hue <= 76) & (bl > 0.76)] = 2           # robe (lit and shadow)
cls[(C >= 40) & (hue > 76)] = 3                                       # gold
cls[(C >= 18) & (hue > 62) & (bl < 0.56) & (L > 52)] = 5              # snake belly
cls[(L > 82) & (C < 16)] = 6                                          # white
cls[(L < 17) & (C < 10)] = 7                                          # black
cls[(a > 38) & (a > 0.95 * b) & (C > 45)] = 8                         # red
cls = np.asarray(Image.fromarray(cls).filter(ImageFilter.ModeFilter(5)))
out = lab.copy()
for k, spool in SPOOL.items():
    m = (cls == k) & ~bg
    if not m.any(): continue
    t = rgb2lab(hx(spool)[None, None])[0, 0]
    out[m, 0] = np.clip(t[0] + 0.7 * (L[m] - L[m].mean()), 0, 100); out[m, 1] = t[1]; out[m, 2] = t[2]
rgb = np.clip(lab2rgb(out), 0, 1); rgb[bg] = im[bg]
Image.fromarray((rgb * 255).astype(np.uint8)).save(sys.argv[2])
print({NAMES[k]: round(float(((cls == k) & ~bg).mean() * 100), 1) for k in SPOOL})
