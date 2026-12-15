"""Quick lit look at a labelled npz: front/back/sides + both heads (yaw 0/+-35).  usage: q_look.py IN.npz OUT.jpg"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, rv
z = np.load(sys.argv[1]); V = z["v"].astype(np.float32); F = z["f"]; L = z["l"]
lk = rv.Look(V, F, L)
lo, hi = V.min(0), V.max(0); cen = (lo + hi) / 2; half = float((hi[2] - lo[2]) / 2 * 1.03)
t = rv.turnaround(lk, yaws=(0, 90, 180, 270), W=700, Hh=760, mode="lit", centre=cen, half=half, title="lit ")
HEADS = {"groom": ((-16.4, -9.9, 97.0), 13.6), "bride": ((11.0, -15.0, 89.0), 70.0)}
tiles = []
for who, (o, yw) in HEADS.items():
    for d in (0, -35, 35):
        im, _ = lk.shot(np.array(o), 13, yw + d, 0, 700, mode="lit"); tiles.append(rv.label(im, f"{who} y{d}"))
g = rv.grid(tiles, 3)
from PIL import Image
out = Image.new("RGB", (max(t.width, g.width), t.height + g.height), (255, 255, 255)); out.paste(t, (0, 0)); out.paste(g, (0, t.height))
out.save(sys.argv[2], quality=88); print("wrote", sys.argv[2])
