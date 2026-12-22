"""internal: mala close-ups. look_mala.py mesh.npz [labels.npy] out.png"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0])
import numpy as np, job, rv
a = sys.argv[1:]
z = np.load(a[0]); V, F = z["v"], z["f"]
L = np.load(a[1]) if len(a) > 2 else z["l"]
lk = rv.Look(V, F, L)
tiles = []
for (p, half, y, e) in [([5, -38, 40], 9, 0, 0), ([5, -38, 40], 9, 0, 0), ([-8, -35, 52], 8, -30, 10), ([20, -30, 50], 8, 40, 10),
                        ([5, -40, 22], 8, 0, -30), ([0, 0, 64], 18, 180, 10), ([-18, -20, 62], 10, -90, 0), ([22, -15, 60], 10, 90, 0)]:
    mode = "grey" if len(tiles) == 1 else "lit"
    im, _ = lk.shot(p, half, y, e, 420, mode=mode); tiles.append(rv.label(im, f"{mode} y{y} e{e}"))
rv.grid(tiles, 4).save(a[-1])
