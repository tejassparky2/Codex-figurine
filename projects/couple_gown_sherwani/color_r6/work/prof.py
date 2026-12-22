import sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import r6, hmap, snapview
d = r6.load(Path("work/t_g/groom.npz")); c = [34.5, -6.5, 87.8]
V, F, L = d["v"], d["f"], d["l"]; sel = r6.ball(V, F, c, 6.4)
pr = hmap.Proj(V, F, c, snapview.view_dir(45, 0), [0, 0, 1], 4, 60, sel)
rg = np.load("work/rg_G4_45.jpg.npy"); ok = pr.ids >= 0; lab = np.where(ok, L[np.maximum(pr.ids, 0)], -1)
cen = V[F].mean(1)
for x in (60, 150, 330, 430):
    print("col", x)
    for y in range(120, 330, 8):
        i = pr.ids[y, x]
        print(f"  y{y} H {pr.H[y,x]:.2f} rg {rg[y,x]} lab {lab[y,x]} p {np.round(cen[i],2) if i>=0 else None}")
