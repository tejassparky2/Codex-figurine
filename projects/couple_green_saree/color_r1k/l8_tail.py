"""r1l: bride L brow tail close-up at the owner's yaw +35 and front, 120 px/mm: grey | r1j | r1l"""
import sys; sys.path.insert(0, '.')
import numpy as np
import k_common as kc
from k_common import hc, ffcam, rv, r1e
z0 = kc.load_final("bride"); z1 = hc.load("bride", kc.WORK / "bride_l.npz")
l0, l1 = hc.look(z0), hc.look(z1)
o, eu, ev, en, _ = hc.frame("bride")
rows = []
for nm, ab in (("L tail", (5.6, 2.0)), ("R head", (-1.9, 2.2)), ("L head", (1.9, 2.4))):
    for yaw in (0.0, 35.0):
        c = ffcam.cam(o, eu, ev, en, ab, 1.2, 288, yaw=yaw, fov_deg=4.0)
        rows.append(r1e.row([rv.label(ffcam.shot(l0, c, mode="grey"), f"{nm} y{yaw:+.0f} grey"), rv.label(ffcam.shot(l0, c), "r1j"),
                             rv.label(ffcam.shot(l1, c), "r1l"), rv.label(ffcam.shot(l1, c, mode="lit"), "r1l lit")]))
r1e.col(rows).save(kc.REN / "l_bride_brow_ends.jpg", quality=90)
print("ok")
