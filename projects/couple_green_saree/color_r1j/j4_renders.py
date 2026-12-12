"""r1j renders (flat filament colours, Apricot skin #E6BAA8):
  renders/<tag>_<who>_<side>_brow.png : per view one row  grey sculpt | r1h | <tag>, views yaw 0 / +-35 / +-60 and
                                        35 deg above / below, 4.0 mm half view at 480 px = 60 px/mm
  renders/<tag>_<who>_front.png       : art crop | grey | r1h | <tag> at yaw 0 (whole brow + eye area)
usage: j4_renders.py [--tag j] [who ...]"""
import sys, argparse
import numpy as np
from PIL import Image
import j_common as jc
from j_common import hc, r1e, rv
import ffcam

ap = argparse.ArgumentParser()
ap.add_argument("who", nargs="*", default=["groom", "bride"])
ap.add_argument("--tag", default="j")
args = ap.parse_args()
VIEWS = [(0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (0, 35), (0, -35)]
ARTBOX = {"groom": (228, 55, 335, 105), "bride": (355, 85, 440, 135)}
HALF, W = 4.0, 480


def shots(looks, who, ab, views, half, W, tags):
    o, eu, ev, en, _ = jc.r1e.frame(who)
    rows = []
    for (y, e) in views:
        c = ffcam.cam(o, eu, ev, en, ab, half, W, yaw=y, elev=e, fov_deg=4.0)
        t = [rv.label(ffcam.shot(looks[-1], c, mode="grey"), f"grey y{y:+d} e{e:+d}")]
        t += [rv.label(ffcam.shot(lk, c, mode="flat"), f"{tg} y{y:+d} e{e:+d}") for lk, tg in zip(looks, tags)]
        rows.append(r1e.row(t))
    return r1e.col(rows)


for who in args.who:
    z0, _ = jc.load_in(who)
    z1 = hc.load(who, jc.WORK / f"{who}_{args.tag}.npz")
    looks = [hc.look(z0), hc.look(z1)]
    tags = ["r1h", "r1" + args.tag]
    for side in ("R", "L"):
        mp = np.load(jc.WORK / f"maps_{who}_{side}.npz")
        a, b, _ = hc.abh(who, mp["c"][None])
        sheet = shots(looks, who, (float(a[0]), float(b[0])), VIEWS, HALF, W, tags)
        sheet.save(jc.REN / f"{args.tag}_{who}_{side}_brow.png")
    sheet = shots(looks, who, (0.0, 1.2), [(0, 0)], 6.5, 720, tags)
    art = Image.open(hc.ART).convert("RGB").crop(ARTBOX[who])
    art = rv.label(art.resize((720, int(art.height * 720 / art.width)), Image.LANCZOS), f"art ({who})")
    r1e.row([art, sheet]).save(jc.REN / f"{args.tag}_{who}_front.png")
    print("wrote", who, flush=True)
    del looks
