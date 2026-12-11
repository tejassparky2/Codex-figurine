"""Render labels: kview.py LABELS.npy OUT.png [face|full]  (filament preview colours; front = -Y)."""
import sys, numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work/tools"); import rv
from PIL import Image
HEX = ["#8D4931", "#141416", "#F4F4F4", "#B9B9B9"]
if sys.argv[1].endswith(".npz"):
    z = np.load(sys.argv[1]); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16)
else:
    z = np.load("intake/mesh.npz"); V = z["v"]; F = z["f"]; L = np.load(sys.argv[1]).astype(np.int16)
mode = sys.argv[3] if len(sys.argv) > 3 else "full"
V2 = V
lk = rv.Look(V2, F, L, HEX)
if mode == "face":
    c, half, views = np.array([4.0, 0, 92.0]), 24.0, ((0, 0), (-35, 0), (35, 0), (0, 25))
else:
    c, half, views = np.array([0.0, 0, 65.0]), 70.0, ((0, 0), (90, 0), (180, 0), (-90, 0))
ims = [lk.shot(c, half, yaw=y, elev=e, W=900, mode="lit")[0] for y, e in views]
s = Image.new("RGB", (900 * len(ims), 900), "white")
for i, im in enumerate(ims): s.paste(im, (900 * i, 0))
s.save(sys.argv[2]); print("ok")
