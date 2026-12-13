"""color_v8 nath sheet: art (v8 front crop) | customer photo jewellery close-up | model clay + filament colour at
yaw 0 / -35 / -70 / below, same lens.  usage: r_nath.py in.npz"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8, rv
from PIL import Image
z = np.load(sys.argv[1]); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
o, R, U, N, D = v8.frame("bride"); umid = json.load(open(H / "work/n1.json"))["umid"]; yaw0 = v8.heads()["bride"]["yaw_deg"]
c = V[F].mean(1); m = (np.linalg.norm(c - o, axis=1) < 16) & (z["person"] == 1)
rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
lk = rv.Look(V[vs], rm[F[m]], L[m])
p = o + R * (umid + 1.2) + U * (-4.9)
S = 420
tiles = []
art = Image.open(H.parent / "approved/couple_photo_v8_front_4k.png").convert("RGB").crop((1563, 467, 1777, 680)).resize((S, S))
tiles.append(rv.label(art, "v8 art"))
ph = H.parent / "art/hd/photo_jewellery_closeup_hd.png"
if ph.exists():
    im = Image.open(ph).convert("RGB"); w, h = im.size; s = min(w, h); tiles.append(rv.label(im.crop(((w - s) // 2, 0, (w - s) // 2 + s, s)).resize((S, S)), "photo"))
for mode in ("grey", "flat"):
    for (yw, el) in ((0, 0), (-35, 0), (-70, 0), (0, -45)):
        im, _ = lk.shot(p, 4.0, yw + yaw0, el, S, mode=mode); tiles.append(rv.label(im, f"{mode} y{yw} e{el} {S / 8:.0f}px/mm"))
rv.grid(tiles, 5).save(H / "renders/nath_sheet.png")
print("ok")
