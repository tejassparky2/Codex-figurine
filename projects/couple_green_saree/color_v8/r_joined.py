"""color_v8 joined renders (both people, the whole final npz): front / +-30 / back hero + crops of the contact seam
between him and her.  usage: r_joined.py in.npz TAG"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, rv
z = np.load(sys.argv[1]); TAG = sys.argv[2]
V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
lk = rv.Look(V, F, L)
lo, hi = V.min(0), V.max(0); cen = (lo + hi) / 2
im = rv.turnaround(lk, yaws=(0, 30, -30, 180), W=620, Hh=1000, mode="flat", centre=cen, half=float((hi[2] - lo[2]) / 2 * 1.04),
                   title="joined")
im.convert("RGB").save(H / f"renders/{TAG}_joined.jpg", quality=90)
tiles = []
for (p, half, yw, el, nm) in (((3, -12, 95), 22, 0, 0, "seam front torso"), ((3, -12, 140), 22, 0, 0, "seam chest/arm"),
                              ((3, -6, 40), 25, 0, 0, "seam legs"), ((10, 10, 140), 22, 180, 0, "seam back")):
    img, _ = lk.shot(np.array(p, float), half, yw, el, 700, mode="flat"); tiles.append(rv.label(img, nm))
rv.grid(tiles, 4).convert("RGB").save(H / f"renders/{TAG}_seams.jpg", quality=90)
print("ok")
