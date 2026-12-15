"""Round-2 owner renders (lit filament colours, light background).  Both parts placed together = concatenated (the parts
keep the whole's coordinates).  Gold is shown GOLD (the look after brushing); r2_gold_map.jpg shows it as printed.
usage: r2_renders.py OLD_WHOLE.npz NEW_WHOLE.npz|parts groom.npz bride.npz OUTDIR   (parts = the two parts together)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "color_r1" / "tools"))
import numpy as np, rv
old, new, gp, bp, OUT = sys.argv[1:6]; OUT = Path(OUT)
def load(p, gold=None):
    z = np.load(p); L = z["l"].astype(np.int16).copy()
    if gold is not None and gold in z.files: L[z[gold].astype(bool)] = 6
    return z["v"].astype(np.float32), z["f"].astype(np.int64), L
Vg, Fg, Lg = load(gp); Vb, Fb, Lb = load(bp, "brush_gold")
V = np.vstack([Vg, Vb]); F = np.vstack([Fg, Fb + len(Vg)]); L = np.r_[Lg, Lb]
lk = rv.Look(V, F, L); lo, hi = V.min(0), V.max(0); cen = (lo + hi) / 2; half = float((hi[2] - lo[2]) / 2 * 1.30)
hero, _ = lk.shot(cen, half, 0, 0, 1400, mode="lit", Hh=1400); hero.convert("RGB").save(OUT / "r2_hero_front.png")
rv.turnaround(lk, yaws=(0, 90, 180, 270), W=700, Hh=760, mode="lit", centre=cen, half=half, title="r2 lit ").convert("RGB").save(OUT / "r2_turnaround.jpg", quality=92)
lo_ = rv.Look(*[a for a in (lambda z: (z["v"].astype(np.float32), z["f"].astype(np.int64), z["l"]))(np.load(old))])
ln_ = lk if new == "parts" else rv.Look(*[a for a in (lambda z: (z["v"].astype(np.float32), z["f"].astype(np.int64), z["l"]))(np.load(new))])
SPOTS = [("her back", (32, 10, 40), 30, 240), ("her back", (32, 10, 40), 30, 200), ("bangles", (-8, -18, 26), 12, 0),
         ("bangles", (-8, -18, 26), 12, 30), ("her palm (on his chest)", (-12, -6, 47), 9, 90), ("her shoulder (front)", (46, -40, 67), 8, -20), ("her sleeve end (back)", (42, 22, 26), 10, 240), ("his nose / left lens", (-17.5, -10, 97.5), 5, 13.6)]
tiles = []
for nm, o, h, yw in SPOTS:
    for tag, l in (("r1 BEFORE", lo_), ("r2 AFTER", ln_)):
        im, _ = l.shot(np.array(o, float), h, yw, 0, 600, mode="lit"); tiles.append(rv.label(im.convert("RGB"), f"{tag}: {nm} yaw {yw}"))
rv.grid(tiles, 4).save(OUT / "r2_back_closeups.jpg", quality=88); print("wrote", OUT)
