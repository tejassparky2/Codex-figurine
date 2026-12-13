"""r1m review renders (li vs m, flat filament colours, Apricot skin), as color_r1k/l3_renders.py:
  renders/m_faces_vs_art.jpg  art crop | li | m (face frame front)
  renders/m_owner_view.jpg    owner's side camera (yaw +35): li lit | m lit | grey clay, groom row + bride row
  renders/m_collar_stole.jpg  groom collar / mala / stole and bride neckline / necklaces / border: grey | li | m"""
import numpy as np
from PIL import Image
import m_common as mc
from m_common import hc, rv, r1e
from h_common import ffcam
ARTBOX = {"groom": (228, 55, 335, 105), "bride": (355, 85, 440, 135)}
ra, ro, rc = [], [], []
SPOTS = {"groom": [((-12.0, -2.0, 166.0), 9.0, -16, 0), ((-12.0, -2.0, 166.0), 9.0, -50, 0), ((-8.0, 4.0, 168.0), 9.0, 150, 20),
                   ((-26.0, -4.0, 140.0), 14.0, -40, 0)],
         "bride": [((12.0, -6.0, 158.0), 9.0, 13, 0), ((12.0, -6.0, 158.0), 9.0, 45, 0), ((14.0, 4.0, 160.0), 10.0, 180, 0),
                   ((14.0, -4.0, 110.0), 16.0, 13, 0)]}
for who in ("groom", "bride"):
    z0, _ = mc.load_li(who); z1, _ = mc.load_m(who, "m")
    l0, l1 = hc.look(z0), hc.look(z1)
    o, eu, ev, en, _ = hc.frame(who)
    c = ffcam.cam(o, eu, ev, en, (0.0, 1.2), 6.5, 720, fov_deg=4.0)
    art = Image.open(hc.ART).convert("RGB").crop(ARTBOX[who]); art = art.resize((720, int(art.height * 720 / art.width)), Image.LANCZOS)
    ra.append(r1e.row([rv.label(art, f"art ({who})"), rv.label(ffcam.shot(l0, c), f"{who} li"), rv.label(ffcam.shot(l1, c), f"{who} r1m")]))
    co = ffcam.cam(o, eu, ev, en, (0.6, -0.4), 7.5, 900, yaw=35.0, fov_deg=4.0)
    ims = [ffcam.shot(l0, co, mode="lit"), ffcam.shot(l1, co, mode="lit"), ffcam.shot(l0, co, mode="grey")]
    ims = [im if isinstance(im, Image.Image) else Image.fromarray(im) for im in ims]
    ro.append(r1e.row([rv.label(ims[0], f"{who} li lit (owner's side, yaw +35)"), rv.label(ims[1], f"{who} r1m lit"), rv.label(ims[2], f"{who} grey clay")]))
    for (p, half, yaw, el) in SPOTS[who]:
        g = rv.label(l0.shot(p, half, yaw, el, 640, mode="grey", ss=1)[0], f"{who} clay y{yaw} e{el}")
        a = rv.label(l0.shot(p, half, yaw, el, 640, mode="flat", ss=1)[0], "li")
        b = rv.label(l1.shot(p, half, yaw, el, 640, mode="flat", ss=1)[0], "r1m")
        rc.append(r1e.row([g, a, b]))
    del l0, l1
r1e.col(ra).save(mc.REN / "m_faces_vs_art.jpg", quality=92)
r1e.col(ro).save(mc.REN / "m_owner_view.jpg", quality=92)
r1e.col(rc).save(mc.REN / "m_collar_stole.jpg", quality=88)
print("ok")
