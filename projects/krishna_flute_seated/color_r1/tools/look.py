"""internal look at a labelled mesh: look.py mesh.npz [labels.npy] out_prefix   (mesh npz with v, f[, l])
writes <out>_full.png (8 yaws, flat) and <out>_face.png (grey | flat at face yaw 0/+-35/+-60/+-90)."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0])
import numpy as np, job, rv
a = sys.argv[1:]
z = np.load(a[0]); V, F = z["v"], z["f"]
L = np.load(a[1]) if len(a) > 2 else z["l"]
out = a[-1]
lk = rv.Look(V, F, L)
h = job.head()
tiles = []
for y in (0, 45, 90, 135, 180, -135, -90, -45):
    im, _ = lk.shot([0, 0, 65], 68, y, 0, 380, mode="lit"); tiles.append(rv.label(im, f"y{y}"))
rv.grid(tiles, 4).save(out + "_full.png")
p = h["origin"] + 1.5 * h["up"]
tiles = []
for mode in ("grey", "flat"):
    for dy in (0, 35, -35, 60, -60, 90, -90):
        im, _ = lk.shot(p, 19, h["yaw"] + dy, 0, 420, mode=mode); tiles.append(rv.label(im, f"{mode} {dy:+d}"))
rv.grid(tiles, 7).save(out + "_face.png")
