import sys, json, numpy as np
from pathlib import Path
ROOT = Path("C:/Users/tejas/Documents/figurines")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
z = np.load("figure_a8.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); lb = z["l"].astype(int)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"]); ctr = (ic[0] - out * 3.5, ic[1]); half = 2.5; PPM = 40
    rl = V[F].mean(1) - o; A_, B_, H_ = rl @ eu, rl @ ev, rl @ en
    keep = (np.abs(A_ - ctr[0]) < half + 1.5) & (np.abs(B_ - ctr[1]) < half + 1.5) & (H_ > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); fid = g["fid"]; W = g["W"]
    for db in (1.5, 0.0, -1.5):
        i = int(round((half - db) * PPM)); row = []
        for j in range(0, W, 4):
            a = ctr[0] - half + (j + 0.5) / PPM; f = fid[i, j]
            row.append(f"{a - ic[0]:+.1f}:{g['h'][i, j]:.2f}{'skbwgr'[lb[f]*1 if lb[f] < 3 else 0] if f >= 0 else '-'}")
        print(nm, "b", db, " ".join(row))
