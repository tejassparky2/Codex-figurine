"""r1c jewellery spots: jv.py model.npz out.jpg -> R armlet, anklet, back waist (colour | clay) at two angles each."""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
import rv
z = np.load(sys.argv[1])
lk = rv.Look(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16))
spots = [("R armlet", [-33, -4, 62], 10, 60, 0), ("R armlet b", [-33, -4, 62], 10, 120, 0), ("R armlet f", [-33, -4, 62], 10, 20, 0),
         ("anklet", [-16, -24, 15], 10, 0, 15), ("anklet side", [-16, -24, 15], 10, 40, 15),
         ("back waist", [0, 22, 32], 18, 180, 0)]
tiles = []
for nm, p, hh, y, el in spots:
    tiles.append(rv.label(lk.shot(np.array(p, float), hh, y, el, 480, mode="lit")[0], nm))
    tiles.append(rv.label(lk.shot(np.array(p, float), hh, y, el, 480, mode="grey")[0], "clay"))
rv.grid(tiles, 4).convert("RGB").save(sys.argv[2], quality=88)
