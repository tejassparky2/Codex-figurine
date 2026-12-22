"""Nath close-up: base_nath.npz (grey body, gold nath) or a coloured npz (v, f, l) at her face-on yaw and +-35 / +-60 /
+-90 / below, next to the customer photo crop.  usage: look_nath.py mesh.npz out.png [half=4]"""
import sys
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv, job
from PIL import Image

z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64)
L = z["l"].astype(np.int16) if "l" in z.files else np.where(z["nath"], 3, 6).astype(np.int16)
half = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
B = job.heads()["bride"]
o, R, U = (np.asarray(B[k], float) for k in ("origin", "right", "up"))
p = o + U * -3.4 + R * 1.6
lk = rv.Look(V, F, L)
tiles = []
for yaw, el in ((12.7, 0), (12.7 + 35, 0), (12.7 - 35, 0), (12.7 + 60, 0), (12.7 + 90, 0), (12.7, -35), (12.7, 35)):
    tiles.append(rv.label(lk.shot(p, half, yaw, el, 360, mode="lit")[0], f"yaw {yaw - 12.7:+.0f} el {el}"))
ph = Image.open("projects/couple_green_saree/color_r1/work/cust_nose.png").convert("RGB").resize((360, 360))
tiles.append(rv.label(ph, "customer photo"))
rv.grid(tiles, 4).save(sys.argv[2])
