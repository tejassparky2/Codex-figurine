"""r1l variant li (r1j whites + lash kept, only the irises evened: one radius, centred, same visible area):
renders/li_faces_vs_art.jpg (art | r1j | r1l | li) and renders/li_owner_view.jpg (yaw +35: r1j | r1l | li)"""
import sys; sys.path.insert(0, '.')
import numpy as np
from PIL import Image
import k_common as kc
from k_common import hc, ffcam, rv, r1e
ARTBOX = {"groom": (228, 55, 335, 105), "bride": (355, 85, 440, 135)}
ra, ro = [], []
for who in ("groom", "bride"):
    zs = [kc.load_final(who), hc.load(who, kc.WORK / f"{who}_l.npz"), hc.load(who, kc.WORK / f"{who}_li.npz")]
    ls = [hc.look(z) for z in zs]
    o, eu, ev, en, _ = hc.frame(who)
    c = ffcam.cam(o, eu, ev, en, (0.0, 1.2), 6.5, 600, fov_deg=4.0)
    art = Image.open(hc.ART).convert("RGB").crop(ARTBOX[who]); art = art.resize((600, int(art.height * 600 / art.width)), Image.LANCZOS)
    ra.append(r1e.row([rv.label(art, f"art ({who})")] + [rv.label(ffcam.shot(l, c), f"{who} {t}") for l, t in zip(ls, ("r1j", "r1l", "r1l-iris-only (li)"))]))
    co = ffcam.cam(o, eu, ev, en, (0.6, -0.4), 7.5, 800, yaw=35.0, fov_deg=4.0)
    ro.append(r1e.row([rv.label(ffcam.shot(l, co, mode="lit"), f"{who} {t} yaw +35") for l, t in zip(ls, ("r1j", "r1l", "li"))]))
    del ls
r1e.col(ra).save(kc.REN / "li_faces_vs_art.jpg", quality=92)
r1e.col(ro).save(kc.REN / "li_owner_view.jpg", quality=92)
print("ok")
