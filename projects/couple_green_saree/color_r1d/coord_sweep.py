"""Coordinator's independent close-up sweep of the r1d finals (PROVEN_METHODS B4), ~50 px/mm flat filament colours.
usage: coord_sweep.py groom.npz bride.npz outdir"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import r1d, rv
g, b, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)


def row(t):
    w = sum(x.width for x in t); h = max(x.height for x in t)
    o = Image.new("RGB", (w, h), (255, 255, 255)); x0 = 0
    for x in t:
        o.paste(x, (x0, 0)); x0 += x.width
    return o


def col(r):
    w = max(x.width for x in r); h = sum(x.height for x in r)
    o = Image.new("RGB", (w, h), (255, 255, 255)); y0 = 0
    for x in r:
        o.paste(x, (0, y0)); y0 += x.height
    return o


for who, p in (("groom", g), ("bride", b)):
    z = r1d.load(p, who); lk = rv.Look(z["V"], z["f"], z["l"])
    for i, v in enumerate(r1d.FACE_VIEWS):
        t = r1d.face_shots(lk, who, [v], half=5.0, W=500, modes=("grey", "flat"), tag=f"{who} ")
        row(t).save(os.path.join(out, f"face_{who}_{i}_y{v[0]}_e{v[1]}.png"))
    if who == "bride":
        WR = {"a": (13.6, -21.5, 114.0), "b": (26.3, -22.9, 114.8)}
        for k, c in WR.items():
            rr = []
            for (y, e) in ((0, 0), (40, 0), (-40, 0), (0, 50), (0, -50), (180, 0)):
                rr.append(row([rv.label(lk.shot(c, 5.0, y, e, 500, mode="grey")[0], f"grey y{y} e{e}"),
                               rv.label(lk.shot(c, 5.0, y, e, 500, mode="flat")[0], f"flat y{y} e{e}")]))
            col(rr).save(os.path.join(out, f"wrist_{k}.png"))
    # mid-body sheets at 12 yaws, 3 elevations, 25 px/mm (whole-part overview of every boundary)
    c = z["V"].mean(0); zs = (z["V"][:, 2].min(), z["V"][:, 2].max())
    for band, (z0, z1) in enumerate(((zs[0], zs[0] + 65), (zs[0] + 60, zs[0] + 125), (zs[0] + 120, zs[1]))):
        cc = (c[0], c[1], (z0 + z1) / 2); half = (z1 - z0) / 2 + 2
        tiles = [rv.label(lk.shot(cc, half, y, e, 900, mode="flat")[0], f"{who} z{band} y{y} e{e}")
                 for e in (0,) for y in range(0, 360, 45)]
        for k in range(0, len(tiles), 4):
            row(tiles[k:k + 4]).save(os.path.join(out, f"body_{who}_z{band}_{k//4}.png"))
    del lk
print("sweep done")
