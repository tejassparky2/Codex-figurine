"""Quick look: part npz (soled frame, +dz to working) at a point, several yaws, modes grey/lit/flat.
usage: look_at.py part.npz out.png X Y Z HALF [yaws comma] [elev] [dz=1.0] [W=360]"""
import sys
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
a = sys.argv
z = np.load(a[1]); dz = float(a[9]) if len(a) > 9 else 1.0
V = z["v"].astype(float) + [0, 0, dz]
lk = rv.Look(V, z["f"], z["l"])
p = [float(a[3]), float(a[4]), float(a[5])]; half = float(a[6])
yaws = [float(t) for t in a[7].split(",")] if len(a) > 7 else [0]
el = float(a[8]) if len(a) > 8 else 0.0
W = int(a[10]) if len(a) > 10 else 360
tiles = []
for mode in ("grey", "flat"):
    for y in yaws:
        im, _ = lk.shot(p, half, y, el, W, mode=mode); tiles.append(rv.label(im, f"{mode} y{y:.0f} e{el:.0f}"))
rv.grid(tiles, len(yaws)).save(a[2]); print("wrote", a[2])
