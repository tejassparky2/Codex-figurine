"""r1d: chin close-up paint | clay | blend (paint edge drawn on clay).  python dv2.py MESH OUT"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, rv
from PIL import Image, ImageFilter, ImageChops
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
o, U, FY = r.O, r.EV, r.h["yaw"]
lk = rv.Look(V, F, L)
tiles = []
for y, el, dz in ((0, -15, 12.5), (-30, -15, 12.5), (30, -15, 12.5)):
    p = o - U * dz
    lk.set_labels(L); a = lk.shot(p, 5.5, FY + y, el, 800, mode="lit")[0].convert("RGB")
    lk.set_labels(np.zeros_like(L)); b = lk.shot(p, 5.5, FY + y, el, 800, mode="lit")[0].convert("RGB")
    lk.set_labels((L == 1).astype(np.int16)); m = lk.shot(p, 5.5, FY + y, el, 800, mode="flat")[0].convert("L")
    e = ImageChops.difference(m.filter(ImageFilter.MaxFilter(3)), m.filter(ImageFilter.MinFilter(3))).point(lambda v: 255 if v > 40 else 0)
    c = b.copy(); c.paste((255, 0, 0), mask=e)
    tiles += [rv.label(a, f"paint y{y:+d}"), rv.label(c, f"clay + paint edge y{y:+d}")]
rv.grid(tiles, 2).convert("RGB").save(sys.argv[2], quality=90); print("ok")
