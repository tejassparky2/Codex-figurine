"""Seam sheet for the him | her split (RULES 5.14: every glue joint behind / hidden): full figure front, 3/4 and back
with him grey, her pink and the seam faces blue; plus close-ups of the two arm joints.
usage: seam_sheet.py person.npy out.png"""
import sys
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv, job
import meshops

V, F, _ = job.base(); P = np.load(sys.argv[1])
fa, fb, ev = meshops.face_adjacency(F, len(V))
seam = P[fa] != P[fb]
Ls = np.where(P == 1, 8, 6).astype(np.int16)
sv = np.zeros(len(V), bool); sv[ev[seam].ravel()] = True
near = sv[F].any(1)
# thicken the seam line for visibility at full-figure scale (faces within 0.35 mm of a seam vertex)
from scipy.spatial import cKDTree
c = V[F].mean(1)
d, _ = cKDTree(V[sv]).query(c, distance_upper_bound=0.35)
Ls[np.isfinite(d)] = 7
lk = rv.Look(V, F, Ls)
EL = np.linalg.norm(V[ev[seam, 0]] - V[ev[seam, 1]], axis=1)
print(f"seam: {EL.sum():.1f} mm of edges")
top = rv.turnaround(lk, yaws=(0, 35, -35, 180, 145, -145), W=420, Hh=880, mode="lit", title="him grey / her pink / seam blue ")
tiles = []
# joint 1: his right hand on her near upper arm (front); joint 2: his left hand on her far shoulder (back)
for nm, p, half in (("hand on her arm", (-4, -14, 135), 11), ("back hand / wrist", (30, 16, 153), 11)):
    for y in (0, 35, -35, 90, -90, 180):
        tiles.append(rv.label(lk.shot(p, half, y, 0, 280, mode="lit")[0], f"{nm} y{y}"))
bot = rv.grid(tiles, 6)
from PIL import Image
W = max(top.size[0], bot.size[0])
out = Image.new("RGB", (W, top.size[1] + bot.size[1]), (255, 255, 255))
out.paste(top, (0, 0)); out.paste(bot, (0, top.size[1]))
out.save(sys.argv[2])
