"""BEFORE | AFTER lit close-ups.  usage: ba.py before.npz after.npz out.jpg "cx,cy,cz" half "yaw:el,.." [W] [title]"""
import sys
import numpy as np
sys.path.insert(0, '../../..')
import rv
a_, b_, out = sys.argv[1], sys.argv[2], sys.argv[3]
c = [float(t) for t in sys.argv[4].split(",")]; half = float(sys.argv[5])
views = [tuple(float(u) for u in t.split(":")) for t in sys.argv[6].split(",")]
W = int(sys.argv[7]) if len(sys.argv) > 7 else 420; ttl = sys.argv[8] if len(sys.argv) > 8 else ""
H8 = list(rv.HEXPV); H8[3] = "#EFC13A"; H8[0] = "#E6BAA8"
za, zb = np.load(a_), np.load(b_)
A = rv.Look(za["v"], za["f"], za["l"], H8); B = rv.Look(zb["v"], zb["f"], zb["l"], H8)
tiles = []
for yw, el in views:
    tiles.append(rv.label(A.shot(c, half, yw, el, W, mode="lit", ss=2)[0].convert("RGB"), "%s BEFORE y%g e%g" % (ttl, yw, el)))
    tiles.append(rv.label(B.shot(c, half, yw, el, W, mode="lit", ss=2)[0].convert("RGB"), "AFTER"))
rv.grid(tiles, 4).save(out, quality=90); print("wrote", out)
