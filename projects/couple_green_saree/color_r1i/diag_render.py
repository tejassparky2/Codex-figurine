import sys
import r1i_lib as RL
from r1i_lib import hc
from h_common import r1e, rv, ffcam
tags = sys.argv[1].split(","); out = sys.argv[2]
rows = []
for who in ("groom", "bride"):
    o, eu, ev, en, _ = hc.frame(who)
    t = []
    for tg in tags:
        lk = hc.look(hc.load(who) if tg == "in" else hc.load(who, RL.WORK / f"{who}_{tg}.npz"))
        c = ffcam.cam(o, eu, ev, en, (0.0, 2.0), 4.0, 600, yaw=0, elev=0, fov_deg=4.0)
        t.append(rv.label(ffcam.shot(lk, c, mode="flat"), f"{who} {tg}"))
    rows.append(r1e.row(t))
r1e.col(rows).save(out)
