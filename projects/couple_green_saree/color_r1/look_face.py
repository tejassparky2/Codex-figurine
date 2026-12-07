"""Face close-ups for review: per head, the art crop, then grey sculpt + filament colours at yaw 0 / +-35 / +-60 / +-90
(relative to the head's own face-on yaw), flat-lit.  usage: look_face.py mesh.npz out_prefix [half=9]
-> out_prefix_groom.png, out_prefix_bride.png"""
import sys, json
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
from PIL import Image

z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
half = float(sys.argv[3]) if len(sys.argv) > 3 else 9.0
fr = json.load(open("projects/couple_green_saree/color_r1/work/frames.json"))
art = Image.open("projects/couple_green_saree/approved/couple_green_saree_v2.png").convert("RGB")
CROP = {"groom": (228, 20, 318, 140), "bride": (352, 62, 436, 174)}
FACE_YAW = {"groom": -16.4, "bride": 12.7}
lk = rv.Look(V, F, L)

for who in ("groom", "bride"):
    h = fr[who]; p = np.asarray(h["origin"]) + np.asarray(h["up"]) * -1.5
    tiles = [rv.label(art.crop(CROP[who]).resize((300, int(300 * (CROP[who][3] - CROP[who][1]) /
                                                             (CROP[who][2] - CROP[who][0])))), "art")]
    for dy in (0, 35, -35, 60, -60, 90, -90):
        y = FACE_YAW[who] + dy
        tiles.append(rv.label(lk.shot(p, half, y, 0, 300, mode="grey")[0], f"grey {dy:+d}"))
        tiles.append(rv.label(lk.shot(p, half, y, 0, 300, mode="lit")[0], f"{who} {dy:+d}"))
    rv.grid(tiles, 5).save(f"{sys.argv[2]}_{who}.png")
