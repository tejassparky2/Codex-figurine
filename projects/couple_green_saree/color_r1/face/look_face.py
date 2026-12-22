"""a head (whole-frame npz) at the head's face-on yaw + 0 / +-35 / +-60 / +-90 and elev +-30, grey | lit, plus the art.
usage: look_face.py npz who out.png [half]"""
import sys, json
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
from PIL import Image
npz, who, out = sys.argv[1:4]
half = float(sys.argv[4]) if len(sys.argv) > 4 else 7
C = "projects/couple_green_saree/color_r1/"
z = np.load(npz); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16); P = z["person"]
pid = 0 if who == "groom" else 1
fr = json.load(open(C + "work/frames.json"))[who]
art = Image.open("projects/couple_green_saree/approved/couple_green_saree_v2.png").convert("RGB")
CROP = {"groom": (228, 20, 318, 140), "bride": (352, 62, 436, 174)}
FY = {"groom": -16.4, "bride": 12.7}[who]
lk = rv.Look(V, F[P == pid], L[P == pid])
p = np.asarray(fr["origin"]) + np.asarray(fr["up"]) * -1.0
cw = CROP[who]
tiles = [rv.label(art.crop(cw).resize((320, int(320 * (cw[3] - cw[1]) / (cw[2] - cw[0])))), "art")]
for dy, el in ((0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0), (0, 30), (0, -30)):
    tiles.append(rv.label(lk.shot(p, half, FY + dy, el, 320, mode="grey")[0], f"grey {dy:+d} e{el}"))
    tiles.append(rv.label(lk.shot(p, half, FY + dy, el, 320, mode="lit")[0], f"{who} {dy:+d} e{el}"))
rv.grid(tiles, 6).save(out)
