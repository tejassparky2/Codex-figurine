"""before/after crops: grey | li | TAG at given spots.  usage: m5_cmp.py who TAG name "[(p, half, yaw, elev), ...]" [ncol]"""
import sys, os
import numpy as np
import m_common as mc
from m_common import rv
who, tag, name = sys.argv[1:4]
spots = eval(sys.argv[4]); W = int(sys.argv[5]) if len(sys.argv) > 5 else 520
z0, _ = mc.load_m(who, os.environ.get("BASE", "m")); z1, _ = mc.load_m(who, tag)
l0 = rv.Look(z0["V"], z0["f"], z0["l"], mc.HEX); l1 = rv.Look(z1["V"], z1["f"], z1["l"], mc.HEX)
tiles = []
for p, h, y, e in spots:
    for lab, lk, mode in (("grey", l1, "grey"), ("li", l0, "flat"), (tag, l1, "flat")):
        im, _ = lk.shot(p, h, y, e, W, mode=mode); tiles.append(rv.label(im, f"{lab} y{y} e{e}"))
rv.grid(tiles, 6).save(mc.REN / f"m5_{who}_{tag}_{name}.jpg", quality=86)
print("ok")
