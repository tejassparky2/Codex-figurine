"""Customer hero in two skin filaments (owner 2026-12-08): Numakers PLA+ Apricot Skin (#E6BAA8, owner)
PLA Matte Beige (preview #C1A084 measured from the owner's printed bust photo; slicer hex #B79A77). usage: skin_options.py groom.npz bride.npz outdir"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "color_r1d"))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import r1d, rv
g, b, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
G, B = r1d.load(g, "groom"), r1d.load(b, "bride")
V = np.vstack([G["V"], B["V"]]); F = np.vstack([G["f"], B["f"] + len(G["V"])]); L = np.concatenate([G["l"], B["l"]])
lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
opts = [("Numakers PLA+ Apricot Skin", "#E6BAA8", "apricot"), ("Numakers PLA Matte Beige", "#C1A084", "matte_beige")]
tiles = []
for name, hx, tag in opts:
    pal = list(rv.HEXPV); pal[0] = hx
    lk = rv.Look(V, F, L, hexes=pal)
    for y, sfx in ((0, "front"),):
        im, _ = lk.shot(c, half, y, 0, 1400, mode="lit", Hh=2000, ss=3)
        im.save(os.path.join(out, f"hero_{tag}_{sfx}.png"))
    t = im.copy(); d = ImageDraw.Draw(t)
    try:
        f = ImageFont.truetype("arial.ttf", 44)
    except Exception:
        f = ImageFont.load_default()
    tiles.append(t); del lk
w = sum(t.width for t in tiles); o = Image.new("RGB", (w, tiles[0].height), (255, 255, 255)); x = 0
for t in tiles:
    o.paste(t, (x, 0)); x += t.width
o.save(os.path.join(out, "hero_skin_options.png")); print("done")
