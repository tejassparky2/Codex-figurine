"""r3j views: one part at several yaws/elevations, lit or grey. usage: j0_views.py PART OUT half cx,cy,cz "yaw,el;yaw,el" [--modes lit,grey] [--px N] [--cols N]"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "color_r1" / "tools"))
import rv
def look(p):
    z = np.load(p); l_ = z["l"].copy()
    if "brush_gold" in z.files: l_[z["brush_gold"].astype(bool)] = 6
    return rv.Look(z["v"].astype(np.float32), z["f"].astype(np.int64), l_)
a = sys.argv[1:]; opt = {"--modes": "lit,grey", "--px": "600", "--cols": "4"}
for k in list(opt):
    if k in a: i = a.index(k); opt[k] = a[i + 1]; a = a[:i] + a[i + 2:]
L = look(a[0]); cen = np.array([float(x) for x in a[3].split(",")]); t = []
for s in a[4].split(";"):
    y, e = (float(x) for x in s.split(","))
    for m in opt["--modes"].split(","):
        im, _ = L.shot(cen, float(a[2]), y, e, int(opt["--px"]), mode=m); t.append(rv.label(im.convert("RGB"), f"{m} yaw {y:+g} el {e:+g}"))
rv.grid(t, int(opt["--cols"])).save(a[1], quality=92); print(a[1])
