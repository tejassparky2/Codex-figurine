"""r1k2 renders (cut meshes work/<who>_k.npz vs the r1j READY finals), flat filament colours, Apricot skin:
  renders/k2_faces_vs_art.jpg  art crop | r1j | r1k2 (face frame front, 55 px/mm)
  renders/k2_faces_yaw.jpg     yaw 0 / -30 / +30: grey clay | r1k2
  renders/k2_zoom.jpg          120 px/mm per brow / eye: grey | r1j | r1k2"""
import numpy as np
from PIL import Image
import k_common as kc
from k_common import hc, ffcam, rv, r1e

ARTBOX = {"groom": (228, 55, 335, 105), "bride": (355, 85, 440, 135)}
SPOTS = {"groom": [("R brow", (-4.3, 2.0)), ("L brow", (4.1, 2.2)), ("R eye", (-4.1, -0.3)), ("L eye", (4.0, -0.2))],
         "bride": [("R brow", (-4.3, 2.4)), ("L brow", (4.1, 2.6)), ("R eye", (-4.2, 0.0)), ("L eye", (4.0, 0.1))]}
ra, ry, rz = [], [], []
for who in ("groom", "bride"):
    z0 = kc.load_final(who); z1 = hc.load(who, kc.WORK / f"{who}_k.npz")
    l0, l1 = hc.look(z0), hc.look(z1)
    o, eu, ev, en, _ = hc.frame(who)
    c = ffcam.cam(o, eu, ev, en, (0.0, 1.2), 6.5, 720, fov_deg=4.0)
    art = Image.open(hc.ART).convert("RGB").crop(ARTBOX[who]); art = art.resize((720, int(art.height * 720 / art.width)), Image.LANCZOS)
    ra.append(r1e.row([rv.label(art, f"art ({who})"), rv.label(ffcam.shot(l0, c), f"{who} r1j"), rv.label(ffcam.shot(l1, c), f"{who} r1k2")]))
    t = []
    for y in (0, -30, 30):
        cy = ffcam.cam(o, eu, ev, en, (0.0, 1.2), 6.5, 560, yaw=y, fov_deg=4.0)
        t += [rv.label(ffcam.shot(l1, cy, mode="grey"), f"{who} grey y{y:+d}"), rv.label(ffcam.shot(l1, cy), f"{who} r1k2 y{y:+d}")]
    ry.append(r1e.row(t))
    for name, ab in SPOTS[who]:
        cz = ffcam.cam(o, eu, ev, en, ab, 2.4, 576, fov_deg=4.0)
        rz.append(r1e.row([rv.label(ffcam.shot(l1, cz, mode="grey"), f"{who} {name} grey (r1k2 mesh)"),
                           rv.label(ffcam.shot(l0, cz), f"{who} {name} r1j"), rv.label(ffcam.shot(l1, cz), f"{who} {name} r1k2")]))
    del l0, l1
r1e.col(ra).save(kc.REN / "k2_faces_vs_art.jpg", quality=92)
r1e.col(ry).save(kc.REN / "k2_faces_yaw.jpg", quality=92)
r1e.col(rz).save(kc.REN / "k2_zoom.jpg", quality=90)
print("ok")
