import sys; sys.path.insert(0, '.')
import numpy as np
import k_common as kc
from k_common import hc, ffcam, rv, r1e
who = sys.argv[1]; a0, b0, half, yaw = map(float, sys.argv[2:6]); tag = sys.argv[6]
z1 = hc.load(who, kc.WORK / f"{who}_k.npz"); z0 = kc.load_final(who)
o, eu, ev, en, _ = hc.frame(who)
c = ffcam.cam(o, eu, ev, en, (a0, b0), half, 500, yaw=yaw, fov_deg=4.0)
t = []
for z, nm in ((z0, "r1j"), (z1, "r1k2")):
    lk = hc.look(z); t.append(rv.label(ffcam.shot(lk, c, mode="grey"), f"{nm} grey")); t.append(rv.label(ffcam.shot(lk, c), nm)); del lk
r1e.row(t).save(kc.WORK / f"spot_{tag}.png")
