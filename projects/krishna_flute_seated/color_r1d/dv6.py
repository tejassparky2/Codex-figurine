"""r1d: crown lower edge (gold | black hair) paint + clay, yaws 0/+45/-45/+90/-90/180.  python dv6.py MESH OUT"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, rv
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
lk = rv.Look(V, F, L); tiles = []
for y, p in ((0, [-3, -10, 104]), (45, [-15, -6, 104]), (-45, [10, -6, 104]), (90, [-20, 2, 103]), (-90, [18, 2, 103]), (180, [-2, 14, 104])):
    p = np.array(p, float)
    lk.set_labels(L); tiles.append(rv.label(lk.shot(p, 8, y, 10, 560, mode="lit")[0], f"crown y{y:+d}"))
    lk.set_labels(np.zeros_like(L)); tiles.append(rv.label(lk.shot(p, 8, y, 10, 560, mode="lit")[0], f"clay y{y:+d}"))
rv.grid(tiles, 4).convert("RGB").save(sys.argv[2], quality=88); print("ok")
