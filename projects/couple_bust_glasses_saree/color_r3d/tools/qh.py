"""Groom crops with the glasses frame HIDDEN (or shown): before | after | grey clay, lit, ~60 px/mm.
usage: qh.py OUT.jpg BEFORE.npz AFTER.npz FRAME.npy [--show-frame] [--px 480] "name;x,y,z;half;yaw;elev" ...
FRAME.npy: bool per face of BEFORE/AFTER (same faces, or AFTER's own frame given as FRAME2 via 'FRAME.npy,FRAME2.npy')."""
import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "color_r1" / "tools"))
import numpy as np, rv


def look(p, fr, hide):
    z = np.load(p); F = z["f"].astype(np.int64); l_ = z["l"].copy()
    keep = ~fr if hide else np.ones(len(F), bool)
    return rv.Look(z["v"].astype(np.float32), F[keep], l_[keep])


def main():
    a = sys.argv[1:]; show = "--show-frame" in a; a = [x for x in a if x != "--show-frame"]
    px = 480
    if "--px" in a:
        i = a.index("--px"); px = int(a[i + 1]); a = a[:i] + a[i + 2:]
    out, b, c, frs, spots = a[0], a[1], a[2], a[3], a[4:]
    fr = frs.split(","); f1 = np.load(fr[0]).astype(bool); f2 = np.load(fr[-1]).astype(bool)
    kb, kc = look(b, f1, not show), look(c, f2, not show); tiles = []
    for s in spots:
        nm, p, h, y, e = s.split(";")
        p = np.array([float(t) for t in p.split(",")]); h, y, e = float(h), float(y), float(e)
        for k, tag, mode in ((kb, os.environ.get("TAGB", "before"), "lit"), (kc, os.environ.get("TAGA", "after"), "lit"), (kc, "clay", "grey")):
            im, _ = k.shot(p, h, y, e, px, mode=mode)
            tiles.append(rv.label(im.convert("RGB"), f"{tag} {nm} y{y:g} e{e:g} {px / (2 * h):.0f}px/mm"))
    rv.grid(tiles, 3).save(out, quality=90)
    print("wrote", out)


main()
