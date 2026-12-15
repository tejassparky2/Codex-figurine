import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
z = np.load("raw.npz"); V, F = z["v"], z["f"]; L = np.load("lab_seed.npy").astype(int)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX)
t = []
for (c, h, y, el, m) in [((-35.6, -8, 55), 10, 0, 0, "lit"), ((-35.6, -8, 55), 10, 90, 0, "lit"), ((-35.6, -8, 55), 10, -90, 0, "grey"), ((-35.6, -8, 55), 10, 0, 0, "grey"),
                          ((0, 0, 40), 60, 90, 0, "grey"), ((0, 0, 40), 60, 270, 0, "grey"), ((0, 10, 40), 60, 0, 89, "grey"), ((0, 10, 80), 60, 180, 30, "grey")]:
    t.append(rv.label(lk.shot(np.array(c, float), h, y, el, 500, mode=m, Hh=500)[0], f"c{c} h{h} y{y} el{el}"))
rv.grid(t, 4).save("look/s1pot.jpg")
