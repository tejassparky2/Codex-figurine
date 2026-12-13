"""r1k3: spot sheets for the owner's 4 bride circles (+ the other brow tails).  rows = spots, cols = grey | flat | lit
per mesh, at yaw 0 and the owner's yaw (+35).  usage: k13_spots.py OUT.jpg mesh1.npz [mesh2.npz ...]"""
import sys; sys.path.insert(0, '.')
import numpy as np
import k_common as kc
from k_common import hc, ffcam, rv, r1e
from PIL import Image
SPOTS = {"1 R brow head + bindi": (-1.2, 2.1, 1.4), "2 R eye inner corner": (-2.6, 0.2, 0.9),
         "3 L brow tail": (5.3, 2.4, 1.4), "3b R brow tail": (-6.0, 2.0, 1.4), "4 nath": (2.0, -3.7, 1.9)}
OWNER_YAW = 35.0


def sheet(out, paths, W=480, yaws=(0.0, OWNER_YAW), spots=None):
    spots = spots or SPOTS
    o, eu, ev, en, _ = hc.frame("bride")
    looks = [(p.stem, hc.look(hc.load("bride", p))) for p in paths]
    rows = []
    for nm, (a0, b0, half) in spots.items():
        for yaw in yaws:
            c = ffcam.cam(o, eu, ev, en, (a0, b0), half, W, yaw=yaw, fov_deg=4.0)
            t = [rv.label(ffcam.shot(looks[0][1], c, mode="grey"), f"{nm} y{yaw:+.0f} grey")]
            for tag, lk in looks:
                t.append(rv.label(ffcam.shot(lk, c), f"{tag}"))
                t.append(rv.label(ffcam.shot(lk, c, mode="lit"), f"{tag} lit"))
            rows.append(r1e.row(t))
    Wd = max(r.width for r in rows); im = Image.new("RGB", (Wd, sum(r.height for r in rows)), "white"); y = 0
    for r in rows:
        im.paste(r, (0, y)); y += r.height
    im.save(out, quality=90)


if __name__ == "__main__":
    sheet(sys.argv[1], [kc.WORK / p if not p.startswith(("C:", "/")) else p for p in sys.argv[2:]])
