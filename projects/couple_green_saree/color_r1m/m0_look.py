"""quick looks at the owner's circles on li (grey | flat)."""
import sys
import numpy as np
from PIL import Image
import m_common as mc
from m_common import rv, hc
who = sys.argv[1]; tag = sys.argv[2] if len(sys.argv) > 2 else "li"
z, m = mc.load_li(who) if tag == "li" else mc.load_m(who, tag)
lk = rv.Look(z["V"], z["f"], z["l"], mc.HEX)
o, eu, ev, en, _ = hc.frame(who)
spots = eval(sys.argv[3])
tiles = []
for name, p, half, yaws in spots:
    for y in yaws:
        for mode in ("grey", "flat"):
            im, _ = lk.shot(p, half, y[0], y[1], 420, mode=mode)
            tiles.append(rv.label(im, f"{name} {mode} y{y[0]} e{y[1]}"))
rv.grid(tiles, 6).save(mc.REN / f"m0_{who}_{tag}_{sys.argv[4]}.jpg", quality=88)
print("ok", len(tiles))
