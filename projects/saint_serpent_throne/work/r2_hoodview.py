import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
rv.GREY = 7
z = np.load(sys.argv[1]); k = rv.Look(z["v"], z["f"], z["l"].astype(np.int16), pal.PREVIEW_HEX)
H = [(-40, 112.0), (-30, 122.5), (-19, 132.5), (0, 138.5), (19, 132.5), (30, 122.5), (40, 112.0)]
t = [rv.label(k.shot([x, 15, zc], 6.5, 0, 0, 330, mode="lit")[0], f"hood x{x} z{zc}") for x, zc in H]
t += [rv.label(k.shot([x, 15, zc], 6.5, 0, 0, 330, mode="grey")[0], "grey") for x, zc in H]
rv.grid(t, 7).save(sys.argv[2])
