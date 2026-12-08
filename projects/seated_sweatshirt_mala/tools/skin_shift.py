"""skin_shift: move the skin of a render to another filament's skin, keeping shading and everything else.
usage: skin_shift.py in.img out.png --dl -8 --da 2 --db 5 [--mask out_mask.png]
   or: skin_shift.py in.img out.png --target L,a,b [--lscale 1 --cscale 1]   (skin mid-tone -> target; deviations scaled)
Owner-approved look (2026-12-08): the couple_green_saree hero render, flat Apricot #E6BAA8 / Matte Beige #C1A084 under
studio light = skin mid-tone Lab 83.5/14/15.7 and 72.4/8.4/19.1 (L 10-90 pct spread ~15).
Skin mask: hue 35-85 deg, chroma > 10, L 20-95, not near-white, largest connected pieces (face, ears, neck); red beads,
bindi, hair and the white shirt stay out. The Lab shift is blended in with a 3 px soft edge."""
import argparse, numpy as np
from PIL import Image
from scipy import ndimage
from skimage import color
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--dl", type=float, default=0); ap.add_argument("--da", type=float, default=0); ap.add_argument("--db", type=float, default=0)
ap.add_argument("--mask", default=None); ap.add_argument("--target", default=None)
ap.add_argument("--lscale", type=float, default=1.0); ap.add_argument("--cscale", type=float, default=1.0); g = ap.parse_args()
im = np.asarray(Image.open(g.inp).convert("RGB")) / 255.
lab = color.rgb2lab(im); L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
C = np.hypot(a, b); h = np.degrees(np.arctan2(b, a))
sk = (h > 35) & (h < 85) & (C > 10) & (L > 20) & (L < 95)
sk = ndimage.binary_opening(sk, iterations=2)
lb, n = ndimage.label(sk); sz = ndimage.sum(sk, lb, range(1, n + 1))
keep = np.isin(lb, 1 + np.flatnonzero(sz >= 0.05 * sz.max()))
keep = ndimage.binary_closing(keep, iterations=3) & (h > 30) & (C > 6)
# never touch the bindi / lips red (hue < 38 or very saturated) or dark brows, lashes, moustache (L < 38)
keep &= (h > 38) & (C < 45) & (L > 38)
w = ndimage.gaussian_filter(keep.astype(float), 1.5)[..., None]
new = lab.copy()
if g.target:
    t = np.array(list(map(float, g.target.split(",")))); md = np.median(lab[keep], 0)
    new[..., 0] = t[0] + (L - md[0]) * g.lscale; new[..., 1] = t[1] + (a - md[1]) * g.cscale; new[..., 2] = t[2] + (b - md[2]) * g.cscale
    g.dl, g.da, g.db = t - md
else:
    new[..., 0] += g.dl; new[..., 1] += g.da; new[..., 2] += g.db
o = im * (1 - w) + np.clip(color.lab2rgb(new), 0, 1) * w
Image.fromarray((o * 255).round().astype(np.uint8)).save(g.out)
med = np.median(lab[keep], 0); print("skin px", int(keep.sum()), "median Lab before", np.round(med, 1), "after", np.round(med + [g.dl, g.da, g.db], 1))
if g.mask: Image.fromarray((keep * 255).astype(np.uint8)).save(g.mask)
