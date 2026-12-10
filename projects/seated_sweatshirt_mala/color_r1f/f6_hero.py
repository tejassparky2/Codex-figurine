"""r1f hero (FRONT, flat-lit, filament colours) + art side by side + 4-side turnaround, same camera as r1e e2."""
import sys
from pathlib import Path
HB = Path(__file__).resolve().parent
sys.path.insert(0, str(HB.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import rv  # noqa: E402
from PIL import Image  # noqa: E402
OUT = HB / "renders"; OUT.mkdir(exist_ok=True)
z = np.load(HB / "final_r1f.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
lk = rv.Look(V, F, L)
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.03
hero, _ = lk.shot(ctr, half, 0, 0, 1150, mode="lit", Hh=1300); hero.save(OUT / "r1f_hero.png")
art = Image.open(job.JOBD / "art/bust_v2_matte_beige_v5.png").convert("RGB")
a = art.resize((int(art.size[0] * hero.size[1] / art.size[1]), hero.size[1]))
im = Image.new("RGB", (a.size[0] + hero.size[0], hero.size[1]), "white"); im.paste(a, (0, 0)); im.paste(hero, (a.size[0], 0))
im.save(OUT / "r1f_art_vs_model.png")
tiles = [lk.shot(ctr, half, y, 0, 1000, mode="lit", Hh=1300)[0] for y in (0, 90, 180, 270)]
W = sum(t.size[0] for t in tiles); T = Image.new("RGB", (W, tiles[0].size[1]), "white"); x = 0
for t in tiles: T.paste(t, (x, 0)); x += t.size[0]
T.save(OUT / "r1f_turnaround.png"); print("ok")
