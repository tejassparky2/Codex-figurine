import sys; sys.path.insert(0, '.')
import numpy as np
import k_common as kc
from k_common import hc, ffcam, rv, r1e
z = hc.load("groom", kc.WORK / "groom_k.npz"); kind = np.load(kc.WORK / "groom_k_kind.npy")
F = z["f"].astype(np.int64); a, b, h = hc.abh("groom", z["V"][F].mean(1)); L = z["l"]
lk = hc.look(z); o, eu, ev, en, _ = hc.frame("groom")
rows = []
for k_, sg, nm in ((1, -1, "groom R tail"), (2, 1, "groom L tail")):
    m = (kind == k_) & (L == 1)
    i = np.argmax(a[m] * sg); a0, b0 = a[m][i], b[m][i]
    for yaw in (0.0, 35.0 * sg):
        c = ffcam.cam(o, eu, ev, en, (a0, b0 - 0.3), 1.4, 336, yaw=yaw, fov_deg=4.0)
        rows.append(r1e.row([rv.label(ffcam.shot(lk, c, mode="grey"), f"{nm} a{a0:.2f} y{yaw:+.0f} grey"), rv.label(ffcam.shot(lk, c), "r1k2"), rv.label(ffcam.shot(lk, c, mode="lit"), "r1k2 lit")]))
r1e.col(rows).save(kc.REN / "k3_groom_tails_check.jpg", quality=88)
