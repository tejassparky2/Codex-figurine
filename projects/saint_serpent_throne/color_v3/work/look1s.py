import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
z = np.load("raw.npz"); V, F = z["v"], z["f"]; L = np.load("lab_seed.npy").astype(int)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX)
t = []
for (c, h, y, el) in [((0, 0, 75), 78, 0, 0), ((0, 0, 75), 78, 90, 0), ((0, 0, 75), 78, 180, 0), ((-37, 8, 50), 14, 0, 0), ((-37, 8, 50), 14, 90, 0), ((0, -5, 117), 9, 0, 0), ((0,-10,55),18,0,0), ((0,0,20),40,0,0)]:
    t.append(rv.label(lk.shot(np.array(c, float), h, y, el, 500, mode="lit", Hh=500)[0], f"c{c} h{h} y{y}"))
rv.grid(t, 4).save("look/s1.jpg")
