"""Cut surface that follows each figure's own neck, not one tilted plane.

Groom (x<~2) necks at z~125, bride (x>~8) at z~111 (regen bust v1) -- 14 mm apart across a few
mm of x.  The x-transition must sit in the CONTACT ZONE between the two
figures (x ~ 0.3, where the histogram of head vertices bottoms out), not on
either face.  Centred at 1.8 with width 6 it ran from x 1.8 to 7.8 -- across
the bride's face -- so the cut height there was still 120 mm, a slab of the
body's old head survived inside her new face, and the boolean tore along it.

Any single plane steep enough to catch both runs diagonally through
the bride's face (band2.png).  So the cut height is a smooth function of x.
"""
import numpy as np
Z_GROOM, Z_BRIDE = 125.0, 111.0
X0, XW = -1.5, 3.5
def zcut(x):
    t = np.clip((x - X0)/XW, 0, 1)
    t = t*t*(3 - 2*t)
    return Z_GROOM + (Z_BRIDE - Z_GROOM)*t
def r(v):
    return v[:,2] - zcut(v[:,0])
