"""Segment the MANYA reference into the four printable regions."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SRC = "projects/manya keychain/input/manya keychain.jpg"
im = np.array(Image.open(SRC).convert("RGB")).astype(np.int16)
h, w, _ = im.shape
r, g, b = im[..., 0], im[..., 1], im[..., 2]
mx, mn = im.max(2), im.min(2)
sat = mx - mn
val = mx

# --- silhouette --------------------------------------------------------------
# The handbag is near-white (245,240,236) and the paper is 253. A plain
# "not white" test punched a 7 mm hole straight through the bag, so the
# background is identified by CONNECTIVITY instead: paper is the white that
# reaches the image border. The keyring hole is also pure paper but is enclosed
# by the ring, so it is re-opened afterwards by size.
PAPER    = 246
MIN_HOLE = 300          # px; below this an enclosed white patch is JPEG noise

white_px = im.min(2) > PAPER
wl, wn = ndi.label(white_px)
border = set(wl[0].tolist()) | set(wl[-1].tolist()) |          set(wl[:, 0].tolist()) | set(wl[:, -1].tolist())
border.discard(0)

background = np.isin(wl, list(border))
holes = np.zeros_like(background)
kept = []
for i in range(1, wn + 1):
    if i in border:
        continue
    m = wl == i
    a = int(m.sum())
    if a >= MIN_HOLE:
        holes |= m
        kept.append(a)

obj = ~background & ~holes
obj = ndi.binary_closing(obj, np.ones((3, 3))) & ~holes
lab, n = ndi.label(obj)
obj = lab == (np.bincount(lab.ravel())[1:].argmax() + 1)
print("silhouette: %.1f%% of frame; through-holes kept: %s px"
      % (100 * obj.mean(), sorted(kept, reverse=True)))

# --- red: letters + mouth ----------------------------------------------------
# Letter red and skin BOTH satisfy r-g>55. They separate on the green channel:
# letter red is g~26, b~31 (g-b ~ -4); skin is g~153, b~75 (g-b ~ +78).
red = obj & (r > 110) & (r - g > 90) & (g < 95) & (g - b < 25)
red = ndi.binary_opening(red, np.ones((3, 3)))
red = ndi.binary_closing(red, np.ones((5, 5)))

# --- white-ish: handbag + eye whites + letter highlights ---------------------
white = obj & (val > 170) & (sat < 45)
white = ndi.binary_opening(white, np.ones((3, 3)))

# --- skin --------------------------------------------------------------------
skin = obj & (r > 130) & (g > 95) & (r > g + 25) & (g > b + 25) & ~red
skin = ndi.binary_opening(skin, np.ones((3, 3)))
skin = ndi.binary_closing(skin, np.ones((7, 7)))

# --- black: the rest ---------------------------------------------------------
black = obj & ~red & ~white & ~skin

for name, m in [("black", black), ("red", red), ("skin", skin), ("white", white)]:
    print("  %-6s %6.2f%% of object" % (name, 100 * m.sum() / obj.sum()))

np.savez_compressed("projects/manya keychain/relief/masks.npz",
                    obj=obj, red=red, white=white, skin=skin, black=black)

# preview
pv = np.zeros((h, w, 3), np.uint8); pv[...] = 255
pv[black] = (26, 26, 26); pv[red] = (212, 32, 38)
pv[skin] = (231, 157, 107); pv[white] = (242, 231, 222)
Image.fromarray(pv).resize((640, int(640*h/w))).save(
    "projects/manya keychain/relief/seg_preview.png")
print("-> relief/seg_preview.png")
