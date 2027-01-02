"""colour_pics.py MESH.npz OUT_PREFIX --pal ... --art approved.png --face "Him:-30,0:x,y,z:half" ... : the three pictures the owner gets after colouring (shared, 2026-12-22):
PREFIX_front.jpg (approved picture beside the model), PREFIX_4sides.jpg, PREFIX_faces.jpg.  Spool colours, light on, no shadows.  A few seconds."""
import argparse, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "qa")]
import npz_store, quick_render as Q, review_crops as RC  # noqa: F401,E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("mesh"); ap.add_argument("out"); ap.add_argument("--pal", required=True); ap.add_argument("--art"); ap.add_argument("--face", action="append", default=[]); ap.add_argument("--sides", default="Front,Left side,Back,Right side"); ap.add_argument("--shine", type=float, default=1.); a = ap.parse_args(); Q.shine(a.shine)
import mouth_black as MB  # noqa: E402
if R := MB.check(a.mesh, a.pal): sys.exit("NO PICTURES: " + "; ".join(f"black in the mouth, {r[3]} mm2 at {r[0]},{r[1]},{r[2]}" for r in R) + "  -> scripts/qa/mouth_black.py MESH --pal .. --fix OUT (owner 2 Jan 2027: \"how many time I have said no black in mouth\")")
z = np.load(a.mesh); n, h = RC.hexes(a.pal); S = Q.Studio(z["v"].astype("f4"), z["f"].astype("i8"), z["l"].astype(int), h, n.index("gold") if "gold" in n else -1); f = ImageFont.truetype("arial.ttf", 34)


def row(items, w, hh, out):
    o = Image.new("RGB", (len(items) * w, hh + 60), "white"); d = ImageDraw.Draw(o)
    for k, (t, im) in enumerate(items): o.paste(im, (k * w, 60)); d.text((k * w + 20, 12), t, fill="black", font=f)
    o.save(out, quality=92); print(out, o.size)


I = S.shot(0, None, 1000, 1400, fast=True); L = [("Coloured model, spool colours", I)]
if a.art: A = Image.open(a.art).convert("RGB"); A.thumbnail((1000, 1400)); c = Image.new("RGB", (1000, 1400), "white"); c.paste(A, ((1000 - A.width) // 2, (1400 - A.height) // 2)); L.insert(0, ("Approved picture", c))
row(L, 1000, 1400, a.out + "_front.jpg"); row([(t, S.shot(y, None, 700, 900, fast=True)) for t, y in zip(a.sides.split(","), (0, 90, 180, -90))], 700, 900, a.out + "_4sides.jpg"); F = []
for q in a.face: t, ye, p, r = q.split(":"); y, e = map(float, ye.split(",")); p = [float(v) for v in p.split(",")]; r = float(r); F.append((t, S.shot(y, [p[0] - r, p[0] + r, p[1] - r, p[1] + r, p[2] - r, p[2] + r], 900, 900, margin=-.25, elev=e, fast=True)))
if F: row(F, 900, 900, a.out + "_faces.jpg")
