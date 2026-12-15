"""Before | after crops of one part at named spots, lit filament colours (+ grey clay with --clay), ~60 px/mm.
usage: q.py OUT.jpg BEFORE.npz AFTER.npz [--clay] [--px 480] "name;x,y,z;half;yaw;elev" ...
half = half-height in mm (half 4 at 480 px = 60 px/mm).  brush_gold faces shown gold."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "color_r1" / "tools"))
import numpy as np, rv


def look(p):
    z = np.load(p); l_ = z["l"].copy()
    if "brush_gold" in z.files:
        l_[z["brush_gold"].astype(bool)] = 6
    return rv.Look(z["v"].astype(np.float32), z["f"].astype(np.int64), l_)


def main():
    a = sys.argv[1:]; clay = "--clay" in a; a = [x for x in a if x != "--clay"]
    px = 480
    if "--px" in a:
        i = a.index("--px"); px = int(a[i + 1]); a = a[:i] + a[i + 2:]
    out, b, c, spots = a[0], a[1], a[2], a[3:]
    kb, kc = look(b), look(c); tiles = []
    for s in spots:
        nm, p, h, y, e = s.split(";")
        p = np.array([float(t) for t in p.split(",")]); h, y, e = float(h), float(y), float(e)
        row = [(kb, "before", "lit"), (kc, "after", "lit")] + ([(kc, "clay", "grey")] if clay else [])
        for k, tag, mode in row:
            im, _ = k.shot(p, h, y, e, px, mode=mode)
            tiles.append(rv.label(im.convert("RGB"), f"{tag} {nm} y{y:g} e{e:g} {px / (2 * h):.0f}px/mm"))
    rv.grid(tiles, 3 if clay else 2).save(out, quality=90)
    print("wrote", out)


main()
