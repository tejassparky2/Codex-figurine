"""r1i renders (Apricot skin #E6BAA8 only), the r1h h2_renders layout with more views and columns:
  renders/r1i_<who>_brows.png : art crop on top, then per view (yaw 0, +-35, +-60, +-90, above 35, below 35)
                                 grey sculpt | r1e/r1g (in) | r1i A (wrap + smooth) | r1i B (smooth only) | r1i FINAL; 50 px/mm
usage: i4_renders.py"""
import numpy as np
from PIL import Image
import r1i_lib as RL
from r1i_lib import hc
from h_common import r1e, rv, ffcam

VIEWS = [(0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0), (0, 35), (0, -35)]
ARTBOX = {"groom": (228, 55, 335, 105), "bride": (355, 85, 440, 135)}
HALF, W = 5.5, 550                      # 50 px/mm
for who in ("groom", "bride"):
    looks = [("r1e" if who == "groom" else "r1g", hc.look(hc.load(who))),
             ("r1i A wrap+smooth", hc.look(hc.load(who, RL.WORK / f"{who}_i2.npz"))),
             ("r1i B smooth only", hc.look(hc.load(who, RL.WORK / f"{who}_i2s.npz"))),
             ("r1i FINAL (groom: band cut + sawtooth fix, bride: r1g)", hc.look(hc.load(who, RL.WORK / (f"{who}_i6.npz" if who == "groom" else f"{who}_i5.npz"))))]
    o, eu, ev, en, _ = hc.frame(who)
    rows = []
    for (y, e) in VIEWS:
        c = ffcam.cam(o, eu, ev, en, (0.0, 1.4), HALF, W, yaw=y, elev=e, fov_deg=4.0)
        t = [rv.label(ffcam.shot(looks[0][1], c, mode="grey"), f"grey y{y:+d} e{e:+d}")]
        t += [rv.label(ffcam.shot(lk, c, mode="flat"), f"{nm} y{y:+d} e{e:+d}") for nm, lk in looks]
        rows.append(r1e.row(t))
    sheet = r1e.col(rows)
    art = Image.open(hc.ART).convert("RGB").crop(ARTBOX[who])
    art = rv.label(art.resize((W * 2, int(art.height * W * 2 / art.width)), Image.LANCZOS), f"art ({who})")
    r1e.col([art, sheet]).save(RL.I / "renders" / f"r1i_{who}_brows.png")
    # small front-only strip for the checkpoint
    r1e.col([art.resize((W * 2, int(art.height * W * 2 / art.width))), rows[0]]).save(RL.I / "renders" / f"r1i_{who}_front.png")
    print(who, sheet.size)
