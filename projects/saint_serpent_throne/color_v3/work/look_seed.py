import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
z = np.load("raw.npz"); V, F = z["v"], z["f"]; L = np.load("lab_seed.npy").astype(int); S = np.load("serp_seed.npy")
L2 = np.where(S, np.where(L == pal.BLACK, 4, 9), np.where(L == pal.BLACK, 8, 7))   # serpent: black / cyan(stripes); saint: grey, blue = black on saint
lk = rv.Look(V, F, L2, pal.PREVIEW_HEX)
c = np.array([0, 0, 75.0]); t = [rv.label(lk.shot(c, 78, y, el, 450, mode="lit", Hh=650)[0], f"y{y} el{el}") for y, el in ((0, 0), (90, 0), (180, 0), (270, 0), (35, 0), (-35, 0), (0, 60), (180, 60))]
rv.grid(t, 4).save("look/seed.jpg")
