"""evidence render: colour lit | clay grey | colour + clay creases (black) for one camera.  usage:
ev.py model.npz crease.npz out.jpg "cx,cy,cz" half "yaw:el,yaw:el" [W]"""
import sys
import numpy as np
sys.path.insert(0, '../../..')
import rv
src, cz, out = sys.argv[1], sys.argv[2], sys.argv[3]
c = [float(t) for t in sys.argv[4].split(",")]; half = float(sys.argv[5])
views = [tuple(float(u) for u in t.split(":")) for t in sys.argv[6].split(",")]
W = int(sys.argv[7]) if len(sys.argv) > 7 else 420
z = np.load(src); H8 = list(rv.HEXPV); H8[3] = "#EFC13A"; H8[0] = "#E6BAA8"
H9 = H8 + ["#202020"]
L2 = z["l"].astype(np.int64).copy(); L2[np.load(cz)["crease_faces"]] = 6
a = rv.Look(z["v"], z["f"], z["l"], H8); b = rv.Look(z["v"], z["f"], L2, H9)
tiles = []
for yw, el in views:
    tiles.append(rv.label(a.shot(c, half, yw, el, W, mode="lit", ss=2)[0].convert("RGB"), "colour y%g e%g" % (yw, el)))
    tiles.append(rv.label(a.shot(c, half, yw, el, W, mode="grey", ss=2)[0].convert("RGB"), "clay"))
    tiles.append(rv.label(b.shot(c, half, yw, el, W, mode="flat", ss=2)[0].convert("RGB"), "flat + creases black"))
rv.grid(tiles, 3).save(out, quality=88); print("wrote", out)
