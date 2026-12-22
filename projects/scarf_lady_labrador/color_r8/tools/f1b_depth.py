"""f1b_depth.py OUT.jpg : depth (h minus a 1.2 mm blur = local relief) of both eyes in her face frame, with a 0.25 mm grid; helps read the
lid margins and corners on the grey sculpt (the almond = the recessed eyeball between the two lid ridges)."""
import sys, os
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__)); import fgrid
z = np.load(sys.argv[2] if len(sys.argv) > 2 else "C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/color_r7/work/final_r7b.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); keep = np.linalg.norm(C - o, axis=1) < 16; rows = []
for a0, a1 in ((-8.5, -1.5), (2.5, 9.5)):
    g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, -2.0, 1.6, 110); h = np.nan_to_num(g["h"], nan=np.nanmin(g["h"]))
    rel = h - ndi.gaussian_filter(h, 0.5 * 110); im = cv2.applyColorMap(np.clip((rel + 0.2) / 0.4 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)[..., ::-1]
    sh = fgrid.shade(V, F, g); im = (0.55 * im + 0.45 * sh).astype(np.uint8)
    rows.append(fgrid.gridlines(im, g, 0.25))
cv2.imwrite(sys.argv[1], np.vstack(rows)[..., ::-1], [1, 92])
