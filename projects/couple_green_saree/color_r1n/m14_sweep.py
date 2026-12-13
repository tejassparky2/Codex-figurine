# copy of color_r1j/k6_sweep.py loading color_r1m/work meshes
"""r1j phase 2 B4 edge sweep: each part at 40 px/mm, yaw 0 / +-30 / +-60 / +-90 / +-120 / +-150 / 180 and 35 deg above /
below (yaw 0), flat filament colours (Apricot skin) next to the grey sculpt, in z-bands of 50 mm (half view 27 mm,
2160 px).  -> renders/sweep_<TAG>/<who>_z<band>_y<yaw>_e<elev>.jpg (grey | flat).  usage: k6_sweep.py TAG [who ...]"""
import sys, math
import numpy as np
from PIL import Image
import m_common as jc
from m_common import hc, rv
from m_common import r1e

TAG = sys.argv[1]
WHO = sys.argv[2:] or ["groom", "bride"]
PPM, HALF = 40, 27.0
VIEWS = [(y, 0) for y in (0, 30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180)] + [(0, 35), (0, -35)]
out = jc.REN / f"sweep_{TAG}"; out.mkdir(exist_ok=True)
for who in WHO:
    z = jc.load_m(who, TAG)[0]
    lk = hc.look(z)
    V = z["V"]; lo, hi = V[:, 2].min(), V[:, 2].max()
    cx, cy = (V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 1].min() + V[:, 1].max()) / 2
    nb = int(math.ceil((hi - lo) / 50.0))
    half = max(HALF, float(np.max(np.hypot(V[:, 0] - cx, V[:, 1] - cy))) + 1.0)   # whole width in every yaw
    W = int(2 * half * PPM)
    for k in range(nb):
        zc = lo + (k + 0.5) * (hi - lo) / nb
        small = []
        for (y, e) in VIEWS:
            p = (cx, cy, zc)
            g = rv.label(lk.shot(p, half, y, e, W, mode="grey", ss=1)[0], f"{who} z{k} grey y{y} e{e}")
            f = rv.label(lk.shot(p, half, y, e, W, mode="flat", ss=1)[0], f"{who} z{k} {TAG} y{y} e{e} 40px/mm")
            im = r1e.row([g, f]); im.save(out / f"{who}_z{k}_y{y:+d}_e{e:+d}.jpg", quality=88)
            small.append(im.resize((im.width // 5, im.height // 5), Image.LANCZOS))
        rv.grid(small, 4).save(jc.REN / f"sweep_{TAG}_{who}_z{k}_sheet.jpg", quality=88)   # overview, 8 px/mm
        print(who, "band", k, flush=True)
    del lk
