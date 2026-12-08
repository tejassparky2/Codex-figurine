"""b17: put back 2 circle fixtures the b15 csmooth/b16 thorn pass moved (gate7): r1b-boy-crown-top-2 (0.007 mm2 skin
inside the crown-top circle -> white) and r1b-boy-fringe-edge (0.02 mm2 island -> neighbour, specks < 0.05 mm2 within
1.2 mm). usage: b17_circles.py in.npz out.npz"""
import sys, json
sys.path.insert(0, "projects/couple_gown_sherwani/color_r7"); sys.path.insert(0, "scripts")
import numpy as np, r6
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
C = V[F].mean(1); _, ar = r6.normals(V, F); L0 = L.copy()
m = (np.linalg.norm(C - [19.499, -36.847, 126.635], axis=1) < 0.3) & (L == 0); L[m] = 2
reg = np.linalg.norm(C - [16.9, -37.0, 147.4], axis=1) < 1.2
L = r6.clean_specks(V, F, L, reg, None, 0.05, log=lambda *a: None)
print(json.dumps({"crown_top_skin_to_white_mm2": round(float(ar[m].sum()), 4),
                  "fringe_specks_mm2": round(float(ar[(L != L0) & reg].sum()), 4)}))
z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[2], **z)
