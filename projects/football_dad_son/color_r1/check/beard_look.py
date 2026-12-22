"""dad lower face in his face frame (intake), flat labels + grey sculpt, mm grid (a = right, b = up from the eye
midpoint).  usage: beard_look.py turned.npz out.png [half=12] [b0=-15]"""
import sys
sys.path.insert(0, "projects/football_dad_son/color_r1"); sys.path.insert(0, "projects/football_dad_son/color_r1/face")
import numpy as np, rv, ffcam
from PIL import Image, ImageDraw
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
half = float(sys.argv[3]) if len(sys.argv) > 3 else 12.0; b0 = float(sys.argv[4]) if len(sys.argv) > 4 else -15.0
t = np.radians(-15.0); c_, s_ = np.cos(t), np.sin(t)
V = V @ np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]]).T + np.array([0, 0, 1.0])
o, eu, ev, en, D = ffcam.frame("person1")
lk = rv.Look(V, F, L)
W = 960; ppm = W / (2 * half)
tiles = []
for mode in ("flat", "grey"):
    cam = ffcam.cam(o, eu, ev, en, (0.0, b0), half, W)
    im = Image.fromarray(ffcam.shot(lk, cam, mode=mode) if not isinstance(ffcam.shot(lk, cam, mode=mode), Image.Image) else np.asarray(ffcam.shot(lk, cam, mode=mode)))
    d = ImageDraw.Draw(im)
    for k in range(-int(half), int(half) + 1):
        x = W / 2 + k * ppm; y = W / 2 - (k) * ppm
        col = (255, 0, 0) if k == 0 else (0, 160, 255)
        d.line([(x, 0), (x, W)], fill=col if k % 2 == 0 else (120, 200, 255), width=1)
        d.line([(0, y), (W, y)], fill=col if k % 2 == 0 else (120, 200, 255), width=1)
        d.text((x + 2, 2), f"{k}", fill=(255, 0, 0)); d.text((2, y + 1), f"{b0 + k:.0f}", fill=(255, 0, 0))
    tiles.append(im)
rv.grid(tiles, 2).save(sys.argv[2])
