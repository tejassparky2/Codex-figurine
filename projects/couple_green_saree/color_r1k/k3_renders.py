"""r1k renders: k_faces_vs_art.jpg (art crop | r1j | r1k per person, face-frame front, 6.5 mm half view at 720 px
= 55 px/mm) and k_faces_yaw.jpg (yaw 0 / +-30 per face: grey clay | r1k).  usage: k3_renders.py [tag] (labels
from work/<who>_<tag>.npy, default 'final')"""
import sys
import numpy as np
from PIL import Image
import k_common as kc
from k_common import hc, ffcam, rv, r1e

tag = sys.argv[1] if len(sys.argv) > 1 else "final"
ARTBOX = {"groom": (228, 55, 335, 105), "bride": (355, 85, 440, 135)}
HALF, W = 6.5, 720
rows_a, rows_y = [], []
for who in ("groom", "bride"):
    z = kc.load_final(who)
    Ln = np.load(kc.WORK / f"{who}_{tag}.npy")
    lk = hc.look(z)
    o, eu, ev, en, _ = hc.frame(who)
    c = ffcam.cam(o, eu, ev, en, (0.0, 1.2), HALF, W, fov_deg=4.0)
    t_old = rv.label(ffcam.shot(lk, c, mode="flat"), f"{who} r1j")
    lk.set_labels(Ln)
    t_new = rv.label(ffcam.shot(lk, c, mode="flat"), f"{who} r1k")
    art = Image.open(hc.ART).convert("RGB").crop(ARTBOX[who])
    art = art.resize((W, int(art.height * W / art.width)), Image.LANCZOS)
    art = rv.label(art, f"art ({who})")
    rows_a.append(r1e.row([art, t_old, t_new]))
    tiles = []
    for y in (0, -30, 30):
        cy = ffcam.cam(o, eu, ev, en, (0.0, 1.2), HALF, 560, yaw=y, fov_deg=4.0)
        tiles.append(rv.label(ffcam.shot(lk, cy, mode="grey"), f"{who} grey y{y:+d}"))
        tiles.append(rv.label(ffcam.shot(lk, cy, mode="flat"), f"{who} r1k y{y:+d}"))
    rows_y.append(r1e.row(tiles))
    del lk
r1e.col(rows_a).save(kc.REN / f"k_faces_vs_art{'' if tag == 'final' else '_' + tag}.jpg", quality=92)
r1e.col(rows_y).save(kc.REN / f"k_faces_yaw{'' if tag == 'final' else '_' + tag}.jpg", quality=92)
print("ok")
