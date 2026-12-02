"""Turn the segmented MANYA art into a printable 4-colour relief keychain.

This is how the reference object is actually made: a flat-backed plate with the
artwork raised on it in rounded plateaus. Nothing here is image-to-3D -- the
silhouette, the lettering and the figure all come straight from the art, so the
printed part matches it exactly rather than approximately.

Heights come from a distance transform inside each region, mapped through a
circular-cap profile. That is what gives the rounded, moulded look instead of a
pancake: a region rises from its own edge to its cap height over `radius` mm,
then flattens. Narrow features never reach full height, which is correct -- a
2 mm wide finger should not be as proud as the head.
"""
import numpy as np, sys
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, "scripts")
import mesh3mf

STEP      = 2          # image-pixel decimation; 2 -> ~0.126 mm/cell
WIDTH_MM  = 70.0       # finished keychain width (approved "normal size")
PLATE_T   = 3.0        # flat backing plate
LETTER_H  = 1.8        # letters stand off the plate
LETTER_R  = 0.9        # bevel run on the letters, mm
BABY_H    = 7.6        # figure dome above the plate
BABY_R    = 6.0
HAIR_H    = 1.3        # hair + bow sit proud of the face
HAIR_R    = 2.2
BAG_H     = 0.6

PALETTE = ["#1A1A1A", "#D42026", "#E79D6B", "#F2E7DE"]   # black red skin white
BLACK, RED, SKIN, WHITE = 0, 1, 2, 3

d = np.load("projects/manya keychain/relief/masks.npz")
obj, red, white, skin, black = (d[k] for k in ("obj", "red", "white", "skin", "black"))

# ---- split the art into "plate" and "figure" -------------------------------
# The letters define the plate: everything from their top edge down is plate,
# everything above it is the baby. Skin and white are always the baby, wherever
# they fall, so hands resting on the lettering are not sliced off.
ys, xs = np.nonzero(red)
rows = np.bincount(ys, minlength=red.shape[0])
plate_top = int(np.argmax(rows > 40))          # first row holding real letter ink
print("plate top edge at row %d of %d" % (plate_top, red.shape[0]))

yy = np.arange(obj.shape[0])[:, None] * np.ones((1, obj.shape[1]), int)
above = yy < plate_top

letters = red & ~above
lips    = red & above
baby    = skin | white | lips | (black & above)
baby    = ndi.binary_closing(baby, np.ones((9, 9)))
baby    = ndi.binary_fill_holes(baby) & obj
hair    = baby & black
bag     = baby & white & (~ndi.binary_erosion(white, np.ones((3, 3))) | white)

# ---- crop to the object and decimate ---------------------------------------
ys, xs = np.nonzero(obj)
y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
sl = (slice(y0, y1, STEP), slice(x0, x1, STEP))
obj_c, let_c, baby_c, hair_c = obj[sl], letters[sl], baby[sl], hair[sl]
skin_c, white_c, red_c, black_c = skin[sl], white[sl], red[sl], black[sl]
# Decimating can leave two cells touching only at a corner. That corner node is
# shared by four wall quads instead of two, which is a non-manifold edge, so the
# pinch is opened out by filling one of the two empty diagonal partners.
def depinch(m):
    m = m.copy()
    for _ in range(8):
        a = m[:-1, :-1] & m[1:, 1:] & ~m[:-1, 1:] & ~m[1:, :-1]
        b = m[:-1, 1:] & m[1:, :-1] & ~m[:-1, :-1] & ~m[1:, 1:]
        if not (a.any() or b.any()):
            break
        m[:-1, 1:] |= a
        m[:-1, :-1] |= b
    return m

n0 = obj_c.sum()
obj_c = depinch(obj_c)
print("de-pinch: +%d cell(s) to clear corner-only contacts" % (obj_c.sum() - n0))

H, W = obj_c.shape
mm = WIDTH_MM / W                                   # mm per cell
print("grid %d x %d cells at %.4f mm  ->  %.1f x %.1f mm" % (W, H, mm, W*mm, H*mm))

def cap(mask, height, radius):
    """Circular-cap profile: 0 at the region edge, `height` at `radius` inward."""
    if not mask.any() or height <= 0:
        return np.zeros(mask.shape, np.float32)
    dist = ndi.distance_transform_edt(mask) * mm
    t = np.clip(dist / radius, 0, 1)
    return (height * np.sqrt(1.0 - (1.0 - t) ** 2)).astype(np.float32)

z = np.full((H, W), PLATE_T, np.float32)
z += cap(let_c,  LETTER_H, LETTER_R)
z += cap(baby_c, BABY_H,   BABY_R)
z += cap(hair_c, HAIR_H,   HAIR_R)
z += cap(baby_c & white_c, BAG_H, 1.2)
z = ndi.gaussian_filter(z, 0.8)
z[~obj_c] = 0.0
print("height range %.2f .. %.2f mm" % (z[obj_c].min(), z[obj_c].max()))

# ---- colour per cell --------------------------------------------------------
col = np.full((H, W), BLACK, np.int32)
col[red_c]   = RED
col[skin_c]  = SKIN
col[white_c] = WHITE
np.savez_compressed("projects/manya keychain/relief/field.npz",
                    obj=obj_c, z=z, col=col, mm=mm)
area = obj_c.sum()
for i, name in enumerate(["black", "red", "skin", "white"]):
    print("  %-6s %5.2f%%" % (name, 100 * ((col == i) & obj_c).sum() / area))

prev = np.zeros((H, W, 3), np.uint8) + 255
for i, hexs in enumerate(PALETTE):
    c = tuple(int(hexs[1+2*k:3+2*k], 16) for k in range(3))
    m = obj_c & (col == i)
    shade = np.clip(0.45 + 0.55 * z / z.max(), 0, 1)[..., None]
    prev[m] = (np.array(c) * shade[m]).astype(np.uint8)
Image.fromarray(prev).save("projects/manya keychain/relief/relief_preview.png")
print("-> relief/relief_preview.png")
