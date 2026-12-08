"""r1e renders (copy of color_r1d/r1d_renders.py; BEFORE = r1d final, AFTER = r1e final; outputs color_r1e/renders/r1e_*)
r1d renders (BRIEF 'Renders'), working frame, filament colours:
  renders/r1d_turn_WHO.png         LIT 4-side turnaround next to the approved art (one locked lens)
  renders/r1d_face_groom.png       groom face yaw 0/+-35/+-60/+-90 + above/below, r1c BEFORE row vs r1d AFTER row
  renders/r1d_hands_bride.png      bride wrists before vs after (grey | r1c | r1d) at yaw 0/+-40 and from above
  renders/r1d_mala.png             groom mala (G14 bead) before vs after, yaw -16/-50/+20
  renders/r1d_stole.png            groom stole next to the art crop (inner edge evidence)
usage: r1d_renders.py groom_before.npz groom_after.npz bride_before.npz bride_after.npz"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "color_r1d"))
import numpy as np
from PIL import Image
import r1d, rv, ffcam

H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, "renders"); os.makedirs(OUT, exist_ok=True)
ART = os.path.join(r1d.JOBD, "approved", "couple_green_saree_v2.png")
gb, ga, bb, ba = sys.argv[1:5]


def look(p, who):
    z = r1d.load(p, who); return rv.Look(z["V"], z["f"], z["l"])


def art_tile(box, h):
    im = Image.open(ART).convert("RGB").crop(box)
    return rv.label(im.resize((int(im.width * h / im.height), h), Image.LANCZOS), "art")


def row(tiles):
    w = sum(t.width for t in tiles); h = max(t.height for t in tiles)
    out = Image.new("RGB", (w, h), (255, 255, 255)); x = 0
    for t in tiles:
        out.paste(t, (x, 0)); x += t.width
    return out


def col(rows):
    w = max(r.width for r in rows); h = sum(r.height for r in rows)
    out = Image.new("RGB", (w, h), (255, 255, 255)); y = 0
    for r in rows:
        out.paste(r, (0, y)); y += r.height
    return out


# turnarounds (lit) next to the art
ARTBOX = {"groom": (90, 0, 340, 1008), "bride": (280, 40, 560, 1008)}
for who, p in (("groom", ga), ("bride", ba)):
    lk = look(p, who); fy = r1d.FACE_YAW[who]
    t = rv.turnaround(lk, yaws=(fy, fy + 90, fy + 180, fy + 270), mode="lit", title=f"{who} r1e lit ")
    row([art_tile(ARTBOX[who], t.height), t]).save(os.path.join(OUT, f"r1e_turn_{who}.png")); del lk
# groom face before / after
views = [(0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0), (0, 35), (0, -35)]
rows = []
for tag, p in (("r1d ", gb), ("r1e ", ga)):
    lk = look(p, "groom")
    rows.append(row(r1d.face_shots(lk, "groom", views, half=7.0, W=300, ab=(0.0, 0.5), modes=("flat",), tag=tag)))
    if tag == "r1e ":
        rows.append(row(r1d.face_shots(lk, "groom", views, half=7.0, W=300, ab=(0.0, 0.5), modes=("grey",), tag=tag)))
    del lk
col(rows).save(os.path.join(OUT, "r1e_face_groom.png"))
# bride wrists
WR = {"a": (13.6, -21.5, 114.0), "b": (26.3, -22.9, 114.8)}
rows = []
lkb, lka = look(bb, "bride"), look(ba, "bride")
for k, c in WR.items():
    for (y, e) in ((0, 0), (40, 0), (-40, 0), (0, 50)):
        tiles = [rv.label(lkb.shot(c, 5.0, y, e, 300, mode="grey")[0], f"grey y{y} e{e}"),
                 rv.label(lkb.shot(c, 5.0, y, e, 300, mode="flat")[0], f"r1d y{y} e{e}"),
                 rv.label(lka.shot(c, 5.0, y, e, 300, mode="flat")[0], f"r1e y{y} e{e}")]
        rows.append(row(tiles))
col([row(rows[i:i + 2]) for i in range(0, len(rows), 2)]).save(os.path.join(OUT, "r1e_hands_bride.png"))
hand = row([rv.label(lka.shot((20, -21, 114), 9.0, y, 0, 420, mode="lit")[0], f"r1e lit y{y}") for y in (0, 40, -40)])
row([art_tile((355, 385, 505, 470), hand.height), hand]).save(os.path.join(OUT, "r1e_hands_bride_art.png"))
del lkb, lka
# mala + stole
lkb, lka = look(gb, "groom"), look(ga, "groom")
rows = []
for (c, h_) in (((-16.5, -8.7, 157.0), 4.0), ((-14.0, -8.0, 152.0), 13.0)):
    for y in (-16, -50, 20):
        rows.append(row([rv.label(lkb.shot(c, h_, y, 0, 300, mode="grey")[0], f"grey y{y}"),
                         rv.label(lkb.shot(c, h_, y, 0, 300, mode="flat")[0], f"r1d y{y}"),
                         rv.label(lka.shot(c, h_, y, 0, 300, mode="flat")[0], f"r1e y{y}")]))
col(rows).save(os.path.join(OUT, "r1e_mala.png"))
st = row([rv.label(lka.shot((-15.0, -9.0, 118.0), 34.0, y, 0, 420, mode="lit")[0], f"r1e lit y{y}") for y in (-16, -50)])
row([art_tile((140, 140, 320, 700), st.height), st]).save(os.path.join(OUT, "r1e_stole.png"))
print("renders done")
