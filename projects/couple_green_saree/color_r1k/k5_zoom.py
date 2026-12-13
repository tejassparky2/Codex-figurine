"""r1k zoom: per brow / eye close-ups at 120 px/mm, rows = grey | r1j | each label set given (tags)."""
import sys
import numpy as np
import k_common as kc
from k_common import hc, ffcam, rv, r1e
tags = sys.argv[1:] or ["final"]
SPOTS = {"groom": [("R brow", (-4.3, 2.0)), ("L brow", (4.1, 2.2)), ("R eye", (-4.1, -0.3)), ("L eye", (4.0, -0.2))],
         "bride": [("R brow", (-4.3, 2.4)), ("L brow", (4.1, 2.6)), ("R eye", (-4.2, 0.0)), ("L eye", (4.0, 0.1))]}
rows = []
for who in ("groom", "bride"):
    z = kc.load_final(who); lk = hc.look(z); o, eu, ev, en, _ = hc.frame(who)
    sets = [z["l"]] + [np.load(kc.WORK / f"{who}_{t}.npy") for t in tags]
    for name, ab in SPOTS[who]:
        c = ffcam.cam(o, eu, ev, en, ab, 2.4, 576, fov_deg=4.0)
        lk.set_labels(z["l"])
        t = [rv.label(ffcam.shot(lk, c, mode="grey"), f"{who} {name} grey")]
        for L_, tg in zip(sets, ["r1j"] + tags):
            lk.set_labels(L_); t.append(rv.label(ffcam.shot(lk, c, mode="flat"), f"{who} {name} {tg}"))
        rows.append(r1e.row(t))
    del lk
r1e.col(rows).save(kc.REN / f"k_zoom_{'_'.join(tags)}.jpg", quality=90)
print("ok")
