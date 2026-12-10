"""A4 eye compare at the ART camera (yaw -20): art eye crop | A3e | A4 (flat filament colours, both eyes)."""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image, ImageDraw
J = json.load(open("a3_color.json"))["face_frame"]; o = np.array(J["o"]); ev = np.array(J["up"])
tiles = []
art = Image.open("renders/a3_art_eyes.png").convert("RGB"); H = 520; art = art.resize((int(art.width * H / art.height), H)); tiles.append(("ART", art))
for nm, f in (("A3e", "figure_a3e.npz"), ("A4", "figure_a4.npz")):
    z = np.load(f); L = z["l"].astype(np.int16).copy(); L[L == 5] = 3
    lk = rv.Look(z["v"], z["f"], L)
    for mode in ("flat", "lit"):
        im, _ = lk.shot(o + 1.0 * ev, 10.5, yaw=-20, elev=0, W=1080, Hh=520, mode=mode); tiles.append((f"{nm} {mode} y-20", im))
W = max(t[1].width for t in tiles); out = Image.new("RGB", (W, sum(t[1].height + 22 for t in tiles)), (255, 255, 255)); y = 0
for nm, im in tiles:
    ImageDraw.Draw(out).text((8, y + 5), nm, fill=(200, 0, 0)); out.paste(im, (0, y + 22)); y += im.height + 22
out.save("renders/a4_eyes_art_a3e_a4.png"); print("ok")
