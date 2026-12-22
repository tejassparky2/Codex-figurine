"""Figure for the owner: her head as printed at turn 30 / tilt -45 (face up), designed features in colour, with the
printed heights of the nath (gold), the eye whites (white) and the bindi (red) marked.
usage: plan_figure.py labels.npz out.png [turn=30] [tilt=-45]"""
import sys
sys.path.insert(0, "projects/couple_green_saree/color_r1"); sys.path.insert(0, "scripts")
import numpy as np, rv
import pause_plan as pp
from PIL import ImageDraw

z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int); P = z["p"]
turn = float(sys.argv[3]) if len(sys.argv) > 3 else 30.0; tilt = float(sys.argv[4]) if len(sys.argv) > 4 else -45.0
cz, sz = np.cos(np.radians(turn)), np.sin(np.radians(turn))
Vt = pp.tilt(V @ np.array([[cz, sz, 0], [-sz, cz, 0], [0, 0, 1]]), tilt)
m = P == 1
Fh = F[m]; Lh = L[m]
used = np.unique(Fh); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used))
Vh = Vt[used]; Fh = remap[Fh]
c = Vh[Fh].mean(1)
head = c[:, 2] > np.percentile(c[:, 2], 80)
lk = rv.Look(Vh, Fh, Lh)
zf = Vh[Fh][:, :, 2]; lo, hi = zf.min(1), zf.max(1)
hc = c[head].mean(0)
bands = {}
# the features near the face: nath gold = gold faces within 4 mm of the bead centroid ...
for k, nm in ((3, "gold"), (2, "white"), (5, "red"), (1, "black")):
    s = (Lh == k) & head
    if s.any():
        bands[nm] = (float(lo[s].min()), float(hi[s].max()))
tiles = []
for yaw in (90, 0, -90):
    im, cam = lk.shot(hc, 16, yaw, 0, 640, mode="lit")
    d = ImageDraw.Draw(im)
    for nm, col in (("gold", (200, 150, 0)), ("white", (90, 90, 90)), ("red", (190, 20, 20))):
        if nm in bands:
            for zz in bands[nm]:
                p = cam.project(np.array([[hc[0], hc[1], zz]]))[0]
                d.line((0, p[1], 640, p[1]), fill=col, width=1)
                d.text((4 if nm != "white" else 520, p[1] - 12), f"{nm} {zz:.1f}", fill=col)
    tiles.append(rv.label(im, f"her head printed turn {turn:.0f} tilt {tilt:.0f}, view yaw {yaw}"))
rv.grid(tiles, 3).save(sys.argv[2])
print({k: (round(a, 2), round(b, 2)) for k, (a, b) in bands.items()})
