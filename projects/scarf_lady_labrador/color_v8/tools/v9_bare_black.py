"""v9_bare_black.py IN FACES OUT : apply bare_edge `to` labels where to == black (lash / brow / hair walls standing on black clay), protect
faces included (rows looked at on the sheet: every eye row is a lash-ridge or brow wall, never the white or the iris); other rows as
bare_apply.py (never on protect)."""
import sys, numpy as np
z = np.load(sys.argv[1]); D = {k: z[k] for k in z.files}; to = np.load(sys.argv[2])["to"]; L = D["l"].astype(np.int16); pr = D["protect"].astype(bool)
m = (to >= 0) & (to != L) & (((to == 1) & (L == 0)) | ~pr)          # on protect: skin -> black only (never white -> black: spots in the eye white)
print("repaint", int(m.sum()), "faces (black on protect:", int((m & pr).sum()), ")"); L[m] = to[m]; D["l"] = L; np.savez(sys.argv[3], **D)
