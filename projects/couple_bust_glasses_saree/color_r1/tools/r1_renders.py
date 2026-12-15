"""Round-1 owner renders, LIT filament colours on a plain light background (memory previews-normal-not-shadow):
r1_hero_front.png, r1_turnaround.jpg (0/90/180/270, one locked lens), r1_faces.jpg (each face yaw 0/+-35/+-60,
>= 40 px/mm, clay row above), r1_vs_art.jpg, r1_jewellery.jpg (jhumka, bangles, glasses).
usage: r1_renders.py IN.npz OUTDIR"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, rv
from PIL import Image, ImageDraw
z = np.load(sys.argv[1]); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"]
OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
J = Path(__file__).resolve().parents[2]
lk = rv.Look(V, F, L)
lo, hi = V.min(0), V.max(0); cen = (lo + hi) / 2; half = float((hi[2] - lo[2]) / 2 * 1.30)   # 1.30: the bust is as wide as tall, near parts loom
hero, _ = lk.shot(cen, half, 0, 0, 1400, mode="lit", Hh=1400); hero = hero.convert("RGB"); hero.save(OUT / "r1_hero_front.png")
rv.turnaround(lk, yaws=(0, 90, 180, 270), W=700, Hh=760, mode="lit", centre=cen, half=half, title="lit ").convert("RGB").save(OUT / "r1_turnaround.jpg", quality=92)
c = V[F].mean(1)
def sub(o, r):
    m = np.linalg.norm(c - o, axis=1) < r; rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
    return rv.Look(V[vs], rm[F[m]], L[m])
HEADS = {"groom": ((-16.4, -9.9, 97.5), 13.6, 10.0), "bride": ((11.0, -15.0, 89.5), 70.0, 9.0)}
rows = []
for who, (o, yw, hf) in HEADS.items():
    lf = sub(np.array(o), 24)
    for mode in ("grey", "lit"):
        tiles = []
        for dy in (0, -35, 35, -60, 60):
            im, _ = lf.shot(np.array(o), hf, yw + dy, 0, 800, mode=mode); tiles.append(rv.label(im.convert("RGB"), f"{who} {mode} yaw {dy:+d} ({800 / (2 * hf):.0f} px/mm)"))
        rows.append(rv.grid(tiles, 5))
sheet = Image.new("RGB", (rows[0].width, sum(r.height for r in rows)), (255, 255, 255)); y = 0
for r in rows: sheet.paste(r, (0, y)); y += r.height
sheet.save(OUT / "r1_faces.jpg", quality=90)
art = Image.open(J / "input" / "owner_art.png").convert("RGB").resize((1400, 1400))
va = Image.new("RGB", (2800, 1400), (255, 255, 255)); va.paste(art, (0, 0)); va.paste(hero, (1400, 0))
d = ImageDraw.Draw(va); d.text((10, 10), "ART (owner_art.png)", fill=(200, 0, 0)); d.text((1410, 10), "r1 model, lit filament colours", fill=(200, 0, 0))
va.save(OUT / "r1_vs_art.jpg", quality=90)
# jewellery: jhumka = gold above z 75 (bride side); bangles = gold z 20-60 near the wrist; glasses = groom frame
g = (L == 6); ear = g & (c[:, 2] > 75) & (c[:, 0] > 5); ban = g & (c[:, 2] < 60) & (c[:, 2] > 15) & (c[:, 0] < 12)
tiles = []
if ear.any():
    o = c[ear].mean(0); lf = sub(o, 14)
    for yw in (40, 75, 110):
        im, _ = lf.shot(o, 4.5, yw, 0, 700, mode="lit"); tiles.append(rv.label(im.convert("RGB"), f"jhumka yaw {yw}"))
if ban.any():
    o = np.median(c[ban], 0); lf = sub(o, 18)
    for yw in (0, 30, -30):
        im, _ = lf.shot(o, 7.5, yw, 0, 700, mode="lit"); tiles.append(rv.label(im.convert("RGB"), f"bangles yaw {yw}"))
o = np.array([-16.4, -9.9, 100.5]); lf = sub(o, 26)
for yw in (13.6, -30, 55):
    im, _ = lf.shot(o, 14, yw, 0, 700, mode="lit"); tiles.append(rv.label(im.convert("RGB"), f"glasses yaw {yw}"))
rv.grid(tiles, 3).save(OUT / "r1_jewellery.jpg", quality=90)
print("wrote", OUT)
