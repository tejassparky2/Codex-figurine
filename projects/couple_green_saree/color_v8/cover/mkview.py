import numpy as np
R = "../ready/"
for nm, p in (("groom", "glasses/g_D.npz"), ("bride", "final/bride_face3e.npz")):
    z = np.load(R + p); l = z["l"].astype(np.int16).copy(); l[z["cap"].astype(bool)] = 6
    np.savez(f"view_{nm}.npz", v=z["v"], f=z["f"], l=l)
