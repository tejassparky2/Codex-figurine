import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
rv.GREY = 7
z = np.load(sys.argv[1]); k = rv.Look(z["v"], z["f"], z["l"].astype(np.int16), pal.PREVIEW_HEX)
t = []
for y, el in ((0, 0), (0, 40), (35, 25), (-35, 25)):
    t.append(rv.label(k.shot([1, -14, 54], 13, y, el, 450, mode="lit")[0], f"lap y{y} el{el}")); t.append(rv.label(k.shot([1, -14, 54], 13, y, el, 450, mode="grey")[0], "grey"))
rv.grid(t, 4).save(sys.argv[2])
