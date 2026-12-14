import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
rv.GREY = 7
z = np.load(sys.argv[1]); k = rv.Look(z["v"], z["f"], z["l"].astype(np.int16), pal.PREVIEW_HEX)
H = [(-43.5, 108.5), (-36.5, 117), (-25.5, 128), (-6.5, 135), (6.5, 135), (25.5, 128), (36.5, 117), (43.5, 108.5)]
t = [rv.label(k.shot([x, 15, zc], 3.2, 0, 0, 300, mode="lit")[0], f"x{x} z{zc}") for x, zc in H]
t += [rv.label(k.shot([x, 15, zc], 3.2, 0, 0, 300, mode="grey")[0], "grey") for x, zc in H]
rv.grid(t, 8).save(sys.argv[2])
