"""render her model with the traced curves (S.json from run_trace) drawn on top, grey + lit, given yaw/elev list"""
import sys, json
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
from PIL import ImageDraw
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16); P = z["person"]
keep = P == 1
lk = rv.Look(V, F[keep], L[keep])
S = json.load(open(sys.argv[2]))
p = tuple(float(a) for a in sys.argv[3].split(",")); half = float(sys.argv[4])
tiles = []
cols = {"S0": (0, 0, 255), "S1": (255, 0, 255), "S2": (0, 200, 255)}
for y, e in [tuple(map(float, s.split("/"))) for s in sys.argv[5].split(",")]:
    for mode in ("grey", "lit"):
        im, cam = lk.shot(p, half, y, e, 600, mode=mode)
        ids, _ = lk.ids(p, half, y, e, 600)
        d = ImageDraw.Draw(im)
        for nm, v in S.items():
            Q = np.asarray(v["P"])[::5]
            q = cam.project(Q)
            for (u, w, dep) in q:
                ui, wi = int(u), int(w)
                if 0 <= ui < 600 and 0 <= wi < 600 and ids[wi, ui] >= 0:
                    d.point((ui, wi), fill=cols.get(nm, (255, 0, 0)))
        tiles.append(rv.label(im, f"{mode} y{y:.0f} e{e:.0f}"))
rv.grid(tiles, 4).save(sys.argv[6])
